from pathlib import Path
import sys,subprocess as sp,hashlib,shutil,tomllib,json,zlib,os,importlib.util
d=Path(__file__).resolve().parent
r=Path('/root/sheng/UniXNU')
sys.path.insert(0,str(r/'scripts'))
from unixnu import vendor_boot,ramdisk
spec=importlib.util.spec_from_file_location('adt',d.parent/'mi6spro/scripts/patch_adt.py')
adt=importlib.util.module_from_spec(spec);spec.loader.exec_module(adt)
sha=lambda b:hashlib.sha256(b).hexdigest()
base=(d.parent/'P0-07-Auto3s-vendor_boot-BB001468.img').read_bytes()
assert sha(base)=='ae98be6925fcfa5a6ee45cd61b557d13e3c8591e2aea4700cbd7b2bb69b422a5'
out=d/'candidate';out.mkdir(exist_ok=True)
v=vendor_boot.parse(base)
(out/'base.rd').write_bytes(v['ramdisk'])
ramdisk.decode(out/'base.rd',out/'base.fat')
shutil.copy2(out/'base.fat',out/'new.fat')
def read(f,n):return sp.check_output(['mcopy','-i',str(f),'::/EFI/UniXNU/'+n,'-'])
fat=out/'new.fat'
cfg=read(fat,'unixnu.toml');args=tomllib.loads(cfg.decode())['entry'][0]['args']
raw=(d/'vm-results/kernel.macho').read_bytes()
assert sha(raw)=='f1e3d87ac0ab421dd4f99ba5a0db121acda70136e66ce27537d66d5258eb84c2'
old=b'79157BD4-6A8C-45D6-A0EB-11FEA89BDE46'
new=b'AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0'
assert raw.count(old)==1
p=out/'kernel.macho';p.write_bytes(raw.replace(old,new))
os.chdir(r)
os.environ.update(UNIXNU_UEFI='/root/sheng/uefi-sheng',UNIXNU_XNU_ARCH='arm64e',UNIXNU_IOS_VERSION='27.0')
sp.run(['python3','scripts/patch-xnu-entry-probe.py',str(p),'--no-reset'],check=True)
sp.run(['python3','scripts/seal-source-crypto-kernel.py',str(p),'--kernel-args',args],check=True)
a=read(fat,'Payloads/kernel.macho.adt');node,end=adt.parse_node(a,0);assert end==len(a)
product=next(c for c in node['children'] if adt.get_name(c)=='product')
adt.set_prop(product,'product-soc-name',b'Qualcomm Snapdragon 8 Gen 2\0')
ap=out/'kernel.macho.adt';ap.write_bytes(adt.serialize_node(node))
crc=zlib.crc32(p.read_bytes())
cfg=cfg.replace(b'P07 K-BB001468',f'P1-01 Chip48 K-{crc:08X}'.encode())
assert tomllib.loads(cfg.decode())['entry'][0]['args']==args
(out/'unixnu.toml').write_bytes(cfg)
for f,dest in [(p,'Payloads/kernel.macho'),(out/'kernel.macho.crypto-hmac.json','Payloads/kernel.macho.crypto-hmac.json'),(ap,'Payloads/kernel.macho.adt'),(out/'unixnu.toml','unixnu.toml')]:
    sp.run(['mcopy','-o','-i',str(fat),str(f),'::/EFI/UniXNU/'+dest],check=True)
    assert read(fat,dest)==f.read_bytes()
for n in ['Payloads/scratch-data.img','Payloads/kernel.macho.vroot','Payloads/kernel.macho.gpuaddon','Payloads/kernel.macho.trustcache']:
    assert read(out/'base.fat',n)==read(fat,n)
ramdisk.encode(fat,out/'new.rd')
img,_=vendor_boot.pack(v,(out/'new.rd').read_bytes())
assert len(img)==len(base)
dest=d/f'P1-01-Chip48-vendor_boot-{crc:08X}.img';dest.write_bytes(img)
report=dict(file=dest.name,bytes=len(img),sha256=sha(img),kernel_sha256=sha(p.read_bytes()),kernel_crc32=f'{crc:08X}',soc='Qualcomm Snapdragon 8 Gen 2',bootstrap_pages=48,ram_window_gib=9,hardware_verified=False)
(out/'manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
