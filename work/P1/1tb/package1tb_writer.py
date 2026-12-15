#!/usr/bin/env python3
"""Build the 1TB / 455GiB macOS vendor_boot candidate.

Base: the currently verified candidate14 14GiB-window vendor_boot.
Replace: kernel, kernel code-HMAC sidecar, Data seed, boot menu (add data
initialization entry). Keep the 14GiB ADT, vroot, GPU addon and trustcache.
The kernel is an unsealed VM build containing the default Data UUID; this
script patches it to AC9C, applies the host entry-probe patch and seals it
with the base menu arguments before packing.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import tomllib
import zlib

ROOT = Path('/root/sheng')
SHARED = ROOT / 'shared'
BASE = SHARED / 'work/P1/memory16/candidate14/vendor_boot-14G-39612E4C.img'
RAW_KERNEL = SHARED / 'work/P1/1tb/kernel-writer-raw.macho'
SEED = SHARED / 'work/P1/1tb/data-455.dbr'
OUT = SHARED / 'work/P1/1tb/build-writer'
sys.path.insert(0, str(ROOT / 'UniXNU/scripts'))
from unixnu import vendor_boot, ramdisk  # noqa: E402

sha = lambda b: hashlib.sha256(b).hexdigest()
OLD_UUID = b'79157BD4-6A8C-45D6-A0EB-11FEA89BDE46'
NEW_UUID = b'AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0'
BASE_SHA = '41714c0af51700cce5390fe1766dcc3a206258591924264a485faff4f5efa567'
RAW_SHA = 'f5e6ac12cbe7a18bc7b7a472918d181fe53214189db1b78ab3ce2f6ea01f86a6'
SEED_SHA = '5f011eac90370bb246b93103cb808077c21f048a0fb1969cbb356e840328123c'


def extract(base):
    v = vendor_boot.parse(base)
    (OUT / 'base.rd').write_bytes(v['ramdisk'])
    ramdisk.decode(OUT / 'base.rd', OUT / 'base.fat')
    return v


def read_member(fat, name):
    return sp.check_output(['mcopy', '-i', str(fat), '::/EFI/UniXNU/' + name, '-'])


def write_member(fat, name, data):
    path = OUT / 'member.tmp'
    path.write_bytes(data)
    sp.run(['mcopy', '-o', '-i', str(fat), str(path), '::/EFI/UniXNU/' + name], check=True)
    path.unlink()


def make_install_entry(args):
    # Keep the confirm text ASCII so the UEFI menu has no font dependency.
    return (
        '[[entry]]\n'
        'id = "install"\n'
        'title = "Initialize macOS Data and boot"\n'
        'confirm = "Erase macOS Data and initialize it from this installation seed?"\n'
        'confirm_titles = ["Initialize Data and boot"]\n'
        'confirm_args = ["data-reset=1"]\n'
        'type = "xnu"\n'
        'path = "Payloads/kernel.macho"\n'
        'initrd = "Payloads/scratch-data.img"\n'
        f'args = "{args}"\n'
    )


def main():
    base = BASE.read_bytes()
    raw = RAW_KERNEL.read_bytes()
    seed = SEED.read_bytes()
    assert sha(base) == BASE_SHA, sha(base)
    if RAW_SHA is not None:
        assert sha(raw) == RAW_SHA, sha(raw)
    assert sha(seed) == SEED_SHA, sha(seed)
    assert len(base) == 100663296
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'logs').mkdir(exist_ok=True)
    shutil.copy2(BASE, OUT / 'base-vendor_boot.img')
    v = extract(base)
    fat = OUT / 'base.fat'
    shutil.copy2(fat, OUT / 'new.fat')
    newfat = OUT / 'new.fat'
    cfg = read_member(newfat, 'unixnu.toml')
    parsed = tomllib.loads(cfg.decode())
    xnu = next(e for e in parsed['entry'] if e['id'] == 'xnu')
    args = xnu['args']
    assert len([e for e in parsed['entry'] if e['id'] == 'install']) == 0
    assert cfg.count(b'P07 K-BB001468') == 0
    # Add the install entry immediately before the reset entry.
    marker = b'[[entry]]\nid = "reset"'
    assert cfg.count(marker) == 1
    cfg = cfg.replace(marker, make_install_entry(args).encode() + b'\n' + marker, 1)
    # Make the kernel and menu labels identify this candidate.
    old_title = b'14G Window K-39612E4C'
    assert cfg.count(old_title) == 1
    # CRC is added after the final kernel is sealed.
    cfg = cfg.replace(old_title, b'1TB 455G K-CRC_PLACEHOLDER', 1)
    cfg_after = cfg

    # Prepare the kernel with the target UUID.
    k = OUT / 'kernel.macho'
    k.write_bytes(raw)
    assert k.read_bytes().count(OLD_UUID) == 1
    assert k.read_bytes().count(NEW_UUID) == 0
    k.write_bytes(k.read_bytes().replace(OLD_UUID, NEW_UUID, 1))

    env = dict(os.environ)
    env.update(UNIXNU_UEFI=str(ROOT / 'uefi-sheng'), UNIXNU_XNU_ARCH='arm64e', UNIXNU_IOS_VERSION='27.0')
    with (OUT / 'logs/patch-entry-probe.log').open('wb') as log:
        sp.run(['python3', 'scripts/patch-xnu-entry-probe.py', str(k), '--no-reset'], cwd=ROOT / 'UniXNU',
               env=env, stdout=log, stderr=sp.STDOUT, check=True)
    with (OUT / 'logs/seal-source-crypto.log').open('wb') as log:
        sp.run(['python3', 'scripts/seal-source-crypto-kernel.py', str(k), '--kernel-args', args],
               cwd=ROOT / 'UniXNU', env=env, stdout=log, stderr=sp.STDOUT, check=True)
    hmac_json = OUT / 'kernel.macho.crypto-hmac.json'
    assert hmac_json.exists(), 'seal script did not create crypto-hmac sidecar'
    report = json.loads(hmac_json.read_text())
    assert report.get('kernel_sha256') == sha(k.read_bytes()), report
    crc = zlib.crc32(k.read_bytes()) & 0xFFFFFFFF
    cfg = cfg_after.replace(b'1TB 455G K-CRC_PLACEHOLDER', f'1TB 455G K-{crc:08X}'.encode())
    parsed2 = tomllib.loads(cfg.decode())
    assert [e['id'] for e in parsed2['entry']] == ['xnu', 'install', 'reset', 'shutdown']
    assert next(e for e in parsed2['entry'] if e['id'] == 'xnu')['args'] == args
    assert [e['id'] for e in parsed2['entry']] == ['xnu', 'install', 'reset', 'shutdown']
    (OUT / 'unixnu.toml').write_bytes(cfg)

    # Replace only the files that differ from the verified base.
    for dest, data in [
        ('Payloads/kernel.macho', k.read_bytes()),
        ('Payloads/kernel.macho.crypto-hmac.json', hmac_json.read_bytes()),
        ('Payloads/scratch-data.img', seed),
        ('unixnu.toml', cfg),
    ]:
        write_member(newfat, dest, data)
        assert read_member(newfat, dest) == data

    # Everything else must remain byte-identical to the verified base.
    for name in ['Payloads/kernel.macho.adt', 'Payloads/kernel.macho.vroot',
                 'Payloads/kernel.macho.gpuaddon', 'Payloads/kernel.macho.trustcache']:
        assert read_member(newfat, name) == read_member(fat, name), name

    ramdisk.encode(newfat, OUT / 'new.rd')
    img, _ = vendor_boot.pack(v, (OUT / 'new.rd').read_bytes())
    assert len(img) == len(base)
    dest = OUT / 'vendor_boot-1tb-455g.img'
    dest.write_bytes(img)
    # Independent round trip.
    v2 = vendor_boot.parse(img)
    assert v2['ramdisk'] == (OUT / 'new.rd').read_bytes()
    ramdisk.decode(OUT / 'new.rd', OUT / 'verified.fat')
    assert (OUT / 'verified.fat').read_bytes() == newfat.read_bytes()
    for name, expect in [
        ('Payloads/kernel.macho', k.read_bytes()),
        ('Payloads/kernel.macho.crypto-hmac.json', hmac_json.read_bytes()),
        ('Payloads/scratch-data.img', seed),
        ('unixnu.toml', cfg),
    ]:
        assert read_member(OUT / 'verified.fat', name) == expect
    manifest = {
        'file': dest.name,
        'bytes': len(img),
        'sha256': sha(img),
        'base_vendor_boot_sha256': BASE_SHA,
        'raw_kernel_sha256': sha(raw),
        'self_installing_gpt': True,
        'gpt_layout': 'macos-first',
        'final_kernel_sha256': sha(k.read_bytes()),
        'final_kernel_crc32': f'{crc:08X}',
        'data_seed_sha256': sha(seed),
        'data_uuid': NEW_UUID.decode(),
        'entries': [e['id'] for e in parsed2['entry']],
        'install_entry': True,
        'base_adt_sha256': sha(read_member(newfat, 'Payloads/kernel.macho.adt')),
        'base_vroot_sha256': sha(read_member(newfat, 'Payloads/kernel.macho.vroot')),
        'base_gpuaddon_sha256': sha(read_member(newfat, 'Payloads/kernel.macho.gpuaddon')),
        'base_trustcache_sha256': sha(read_member(newfat, 'Payloads/kernel.macho.trustcache')),
        'hardware_verified': False,
    }
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
