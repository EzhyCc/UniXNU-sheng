from pathlib import Path
import sys, subprocess as sp, tomllib, hashlib, shutil, json
sys.path.insert(0, '/root/sheng/UniXNU/scripts')
from unixnu import vendor_boot, ramdisk
sha = lambda b: hashlib.sha256(b).hexdigest()
base = Path('/root/sheng/shared/work/P1/memory16/candidate14/vendor_boot-14G-39612E4C.img').read_bytes()
assert sha(base) == '41714c0af51700cce5390fe1766dcc3a206258591924264a485faff4f5efa567'
out = Path('/root/sheng/shared/work/P1/storage/gptsurvey')
out.mkdir(parents=True, exist_ok=True)
v = vendor_boot.parse(base)
(out/'base.rd').write_bytes(v['ramdisk'])
ramdisk.decode(out/'base.rd', out/'base.fat')
shutil.copy2(out/'base.fat', out/'new.fat')
fat = out/'new.fat'
def read(n): return sp.check_output(['mcopy','-i',str(fat),'::/EFI/UniXNU/'+n,'-'])
cfg = read('unixnu.toml')
args = tomllib.loads(cfg.decode())['entry'][0]['args']
needle = b'native-ufs-probe=9'
assert needle not in cfg
cfg = cfg.replace(b'P0-07', b'P0-07-DIAG', 1) if b'P0-07' in cfg else cfg
# Append the probe token to the existing entry arguments. The TOML args are a
# single line; adding it before the final quote keeps the line format stable.
marker = b' native-source-storage=1'
assert cfg.count(marker) == 1
cfg = cfg.replace(marker, marker + b' ' + needle, 1)
newcfg = cfg
newargs = tomllib.loads(newcfg.decode())['entry'][0]['args']
assert newargs.count('native-ufs-probe=9') == 1
assert newargs.replace(' native-ufs-probe=9', '') == args
assert b'data-reset' not in newcfg
# Give the diagnostic a distinct menu label.
old_title = b'14G Window K-39612E4C'
assert newcfg.count(old_title) == 1
newcfg = newcfg.replace(old_title, b'14G GPT Survey K-39612E4C')
(out/'unixnu.toml').write_bytes(newcfg)
sp.run(['mcopy','-o','-i',str(fat),str(out/'unixnu.toml'),'::/EFI/UniXNU/unixnu.toml'],check=True)
assert read('unixnu.toml') == newcfg
for n in ['Payloads/kernel.macho','Payloads/kernel.macho.adt','Payloads/kernel.macho.crypto-hmac.json','Payloads/kernel.macho.vroot','Payloads/kernel.macho.gpuaddon','Payloads/kernel.macho.trustcache','Payloads/scratch-data.img']:
    assert read(n) == sp.check_output(['mcopy','-i',str(out/'base.fat'),'::/EFI/UniXNU/'+n,'-'])
ramdisk.encode(fat, out/'new.rd')
img, layout = vendor_boot.pack(v, (out/'new.rd').read_bytes())
assert len(img) == len(base)
# independent parse and disk decode
v2 = vendor_boot.parse(img)
assert v2['ramdisk'] == (out/'new.rd').read_bytes()
ramdisk.decode(out/'new.rd', out/'check.fat')
assert (out/'check.fat').read_bytes() == fat.read_bytes()
report = {
  'file': 'vendor_boot-gptsurvey.img',
  'bytes': len(img),
  'sha256': sha(img),
  'base_sha256': sha(base),
  'kernel_sha256': sha(read('Payloads/kernel.macho')),
  'adt_sha256': sha(read('Payloads/kernel.macho.adt')),
  'seed_sha256': sha(read('Payloads/scratch-data.img')),
  'menu_title': '14G GPT Survey K-39612E4C',
  'args_added': 'native-ufs-probe=9',
  'device_write_done': False,
  'note': 'Diagnostic vendor_boot: UFS probe level 9 is read-only and panics after printing LUN0 GPT header and entries; no data/GPT write.'
}
Path('/root/sheng/shared/work/P1/storage/vendor_boot-gptsurvey.img').write_bytes(img)
Path('/root/sheng/shared/work/P1/storage/vendor_boot-gptsurvey.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
