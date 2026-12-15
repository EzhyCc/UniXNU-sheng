from pathlib import Path
import sys, subprocess as sp, tomllib, hashlib, zlib, json, shutil
d = Path('/root/sheng/shared/work/P1')
out = d/'memory16/candidate14'
sys.path.insert(0, '/root/sheng/UniXNU/scripts')
from unixnu import vendor_boot, ramdisk
sha = lambda b: hashlib.sha256(b).hexdigest()
base = (d.parent/'P0-07-Auto3s-vendor_boot-BB001468.img').read_bytes()
assert sha(base) == 'ae98be6925fcfa5a6ee45cd61b557d13e3c8591e2aea4700cbd7b2bb69b422a5'
v = vendor_boot.parse(base)
(out/'base.rd').write_bytes(v['ramdisk'])
ramdisk.decode(out/'base.rd', out/'base.fat')
shutil.copy2(out/'base.fat', out/'new.fat')
fat = out/'new.fat'
def read(n): return sp.check_output(['mcopy','-i',str(fat),'::/EFI/UniXNU/'+n,'-'])
cfg = read('unixnu.toml')
args = tomllib.loads(cfg.decode())['entry'][0]['args']
kpath = out/'kernel.macho'
apath = out/'kernel.macho.adt'
k = kpath.read_bytes(); a = apath.read_bytes()
assert sha(k) == 'd2de0593f37be7922ebeed0e1db388e9d00612213ed4d1ee2b4fa4f4f0f1a8b6'
assert len(k) == 143966208 and len(a) == 18628
crc = zlib.crc32(k)
title = f'14G Window K-{crc:08X}'.encode()
assert cfg.count(b'P07 K-BB001468') == 1
cfg = cfg.replace(b'P07 K-BB001468', title)
assert tomllib.loads(cfg.decode())['entry'][0]['args'] == args
# Keep the P0-07 kernel arguments and all Data-persistence-related files.
(out/'unixnu.toml').write_bytes(cfg)
# seal-source-crypto-kernel emitted this JSON for the P1 candidate kernel; it is
# a per-kernel sidecar, not one of the P0-07 files that may be preserved.
json_src = d/'candidate/kernel.macho.crypto-hmac.json'
json_out = out/'kernel.macho.crypto-hmac.json'
shutil.copy2(json_src, json_out)
assert json.loads(json_out.read_text())['kernel_sha256'] == sha(k)
for f, dest in [(kpath,'Payloads/kernel.macho'), (apath,'Payloads/kernel.macho.adt'), (json_out,'Payloads/kernel.macho.crypto-hmac.json'), (out/'unixnu.toml','unixnu.toml')]:
    sp.run(['mcopy','-o','-i',str(fat),str(f),'::/EFI/UniXNU/'+dest], check=True)
    assert read(dest) == f.read_bytes()
for n in ['Payloads/scratch-data.img','Payloads/kernel.macho.vroot','Payloads/kernel.macho.gpuaddon','Payloads/kernel.macho.trustcache']:
    assert read(n) == sp.check_output(['mcopy','-i',str(out/'base.fat'),'::/EFI/UniXNU/'+n,'-'])
ramdisk.encode(fat, out/'new.rd')
img, layout = vendor_boot.pack(v, (out/'new.rd').read_bytes())
assert len(img) == len(base)
dest = out/f'vendor_boot-14G-{crc:08X}.img'
dest.write_bytes(img)
# Independent round-trip.
v2 = vendor_boot.parse(dest.read_bytes())
assert v2['ramdisk'] == (out/'new.rd').read_bytes()
ramdisk.decode(out/'new.rd', out/'verified.fat')
assert (out/'verified.fat').read_bytes() == fat.read_bytes()
rep = dict(file=dest.name, bytes=len(img), sha256=sha(img), kernel_sha256=sha(k), kernel_crc32=f'{crc:08X}',
           kernel_bootstrap_pages=48, owned_memory_size='0x380000000', owned_memory_floor='0x880000000',
           ramdisk_bytes=len(v['ramdisk']), base_vendor_boot_sha256=sha(base), menu_title=title.decode(),
           data_seed_sha256=sha(read('Payloads/scratch-data.img')), hardware_verified=False)
(out/'vendor-boot-manifest.json').write_text(json.dumps(rep, indent=2)+'\n')
print(json.dumps(rep, indent=2))
