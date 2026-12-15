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

BASE = Path('/root/sheng/shared/work/P1/1tb/build-writer/vendor_boot-1tb-455g.img')
OUT = Path('/root/sheng/shared/work/P1/1tb/build-writer')
TMP = OUT / 'noconfirm-tmp'
TMP.mkdir(parents=True, exist_ok=True)

base = BASE.read_bytes()
v = vendor_boot.parse(base)
(TMP / 'base.rd').write_bytes(v['ramdisk'])
ramdisk.decode(TMP / 'base.rd', TMP / 'base.fat')
shutil.copy2(TMP / 'base.fat', TMP / 'new.fat')
cfg = sp.check_output(['mcopy', '-i', str(TMP / 'new.fat'), '::/EFI/UniXNU/unixnu.toml', '-'])
parsed = tomllib.loads(cfg.decode())
xnu = next(e for e in parsed['entry'] if e['id'] == 'xnu')
install = next(e for e in parsed['entry'] if e['id'] == 'install')
args = install['args'] + ' data-reset=1'
print('install args chars', len(args), 'bytes', len(args.encode()))
assert len(args.encode()) <= 1016, len(args.encode())
assert 'data-reset=' not in install['args']
assert install.get('confirm') is not None

text = cfg.decode()
assert text.count('timeout = 3') == 1
text = text.replace('timeout = 3', 'timeout = 10', 1)
start = text.index('[[entry]]\nid = "install"')
end = text.index('[[entry]]', start + 10)
block = (
    '[[entry]]\n'
    'id = "install"\n'
    f'title = "{install["title"]}"\n'
    'type = "xnu"\n'
    f'path = "{install["path"]}"\n'
    f'initrd = "{install["initrd"]}"\n'
    f'args = "{args}"\n'
)
text = text[:start] + block + '\n' + text[end:]
newcfg = text.encode()
p2 = tomllib.loads(newcfg.decode())
ids = [e['id'] for e in p2['entry']]
assert ids == ['xnu', 'install', 'reset', 'shutdown'], ids
assert p2['boot']['timeout'] == 10
i2 = next(e for e in p2['entry'] if e['id'] == 'install')
assert 'confirm' not in i2 and 'confirm_titles' not in i2 and 'confirm_args' not in i2
assert i2['args'].endswith(' data-reset=1')
assert next(e for e in p2['entry'] if e['id'] == 'xnu')['args'] == xnu['args']
(TMP / 'unixnu.toml').write_bytes(newcfg)
sp.run(['mcopy', '-o', '-i', str(TMP / 'new.fat'), str(TMP / 'unixnu.toml'), '::/EFI/UniXNU/unixnu.toml'], check=True)
assert sp.check_output(['mcopy', '-i', str(TMP / 'new.fat'), '::/EFI/UniXNU/unixnu.toml', '-']) == newcfg
ramdisk.encode(TMP / 'new.fat', TMP / 'new.rd')
img, _ = vendor_boot.pack(v, (TMP / 'new.rd').read_bytes())
assert len(img) == len(base)
dest = OUT / 'vendor_boot-1tb-455g-noconfirm-install.img'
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
    'install_args_chars': len(args),
    'install_args_bytes': len(args.encode()),
    'timeout': 10,
    'confirm': False,
    'data_reset_arg': 'data-reset=1',
}
(OUT / 'vendor_boot-1tb-455g-noconfirm-install.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
