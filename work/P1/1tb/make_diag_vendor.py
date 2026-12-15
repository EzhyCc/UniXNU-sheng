#!/usr/bin/env python3
from pathlib import Path
import hashlib
import json
import shutil
import subprocess as sp
import sys
import tomllib

sys.path.insert(0, '/root/sheng/UniXNU/scripts')
from unixnu import vendor_boot, ramdisk

BASE = Path('/root/sheng/shared/work/P1/1tb/build-writer/vendor_boot-1tb-455g-noconfirm-install.img')
OUT = Path('/root/sheng/shared/work/P1/1tb/build-writer')
TMP = OUT / 'diag-tmp'
TMP.mkdir(parents=True, exist_ok=True)
base = BASE.read_bytes()
v = vendor_boot.parse(base)
(TMP / 'base.rd').write_bytes(v['ramdisk'])
ramdisk.decode(TMP / 'base.rd', TMP / 'base.fat')
shutil.copy2(TMP / 'base.fat', TMP / 'new.fat')
cfg_bytes = sp.check_output(['mcopy', '-i', str(TMP / 'new.fat'), '::/EFI/UniXNU/unixnu.toml', '-'])
parsed = tomllib.loads(cfg_bytes.decode())
xnu = next(e for e in parsed['entry'] if e['id'] == 'xnu')
assert not any(e['id'] == 'gptdiag' for e in parsed['entry'])
args = xnu['args'] + ' sheng-gpt-diag=1'
assert len(args.encode()) <= 1016, len(args.encode())
block = (
    '[[entry]]\n'
    'id = "gptdiag"\n'
    'title = "GPT diag (panic)"\n'
    'type = "xnu"\n'
    'path = "Payloads/kernel.macho"\n'
    'initrd = "Payloads/scratch-data.img"\n'
    f'args = "{args}"\n\n'
)
cfg = cfg_bytes.decode()
marker = '[[entry]]\nid = "reset"'
assert cfg.count(marker) == 1
cfg = cfg.replace(marker, block + marker, 1)
newcfg = cfg.encode()
p2 = tomllib.loads(newcfg.decode())
ids = [e['id'] for e in p2['entry']]
assert ids == ['xnu', 'install', 'gptdiag', 'reset', 'shutdown'], ids
d = next(e for e in p2['entry'] if e['id'] == 'gptdiag')
assert d['args'].endswith(' sheng-gpt-diag=1')
assert 'data-reset' not in d['args']
assert 'confirm' not in d and 'confirm_args' not in d
(TMP / 'unixnu.toml').write_bytes(newcfg)
sp.run(['mcopy', '-o', '-i', str(TMP / 'new.fat'), str(TMP / 'unixnu.toml'), '::/EFI/UniXNU/unixnu.toml'], check=True)
assert sp.check_output(['mcopy', '-i', str(TMP / 'new.fat'), '::/EFI/UniXNU/unixnu.toml', '-']) == newcfg
ramdisk.encode(TMP / 'new.fat', TMP / 'new.rd')
img, _ = vendor_boot.pack(v, (TMP / 'new.rd').read_bytes())
assert len(img) == len(base)
dest = OUT / 'vendor_boot-1tb-455g-diag-noconfirm.img'
dest.write_bytes(img)
v2 = vendor_boot.parse(dest.read_bytes())
assert v2['ramdisk'] == (TMP / 'new.rd').read_bytes()
ramdisk.decode(TMP / 'new.rd', TMP / 'verified.fat')
assert sp.check_output(['mcopy', '-i', str(TMP / 'verified.fat'), '::/EFI/UniXNU/unixnu.toml', '-']) == newcfg
manifest = {
    'file': dest.name,
    'bytes': len(img),
    'sha256': hashlib.sha256(img).hexdigest(),
    'base': BASE.name,
    'base_sha256': hashlib.sha256(base).hexdigest(),
    'entries': ids,
    'diag_entry': True,
    'diag_args': 'sheng-gpt-diag=1',
    'install_no_confirm': True,
}
(OUT / 'vendor_boot-1tb-455g-diag-noconfirm.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
