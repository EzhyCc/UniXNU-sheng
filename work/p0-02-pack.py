import os,sys,struct,subprocess as s,hashlib,shutil,tomllib,json,hmac
from pathlib import Path as P
import re
if len(sys.argv)!=2 or not re.fullmatch(r'P0-[0-9]{2,3}-[A-Za-z0-9-]{1,14}',sys.argv[1]):
 raise SystemExit('Example: p0-pack.py P0-01-BootReset')
label=sys.argv[1]
out=P(__file__).resolve().parent/f'sheng-27.3-{label}.img'
if out.exists() or list(out.parent.glob('sheng-27.3-'+label.rsplit('-',1)[0]+'-*.img')):
 raise SystemExit('Use a new build number')
os.chdir('/root/sheng/UniXNU')
sys.path.insert(0,'scripts')
from unixnu import ramdisk,runtime
d=P('/root/sheng/p0-work')
base=d/'r39-payload.img'
fat=d/'p0.fat'
p=d/'kernel.macho'
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(vol,name):
 return s.check_output(['mtype','-i',vol,'::/EFI/UniXNU/'+name])
cfg=read(base,'unixnu.toml')
args=tomllib.loads(cfg.decode())['entry'][0]['args']
assert b'data-reset' not in cfg and 'data-persist=2' in args
seed=d/'seed39'
assert read(base,'Payloads/scratch-data.img')==seed.read_bytes()
uid=runtime.seed_uuid(P.cwd(),seed).encode()
assert uid==b'AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0'
raw=(P(__file__).resolve().parent/'p0-02-vm.macho').read_bytes()
assert sha(raw)=='668bdaa1f9fa1a7635267748c03c880245f871a8d87b9eb880e81469ab0a7eb8'
old=b'79157BD4-6A8C-45D6-A0EB-11FEA89BDE46'
assert raw.count(old)==1
p.write_bytes(raw.replace(old,uid))
os.environ.update(UNIXNU_UEFI='/root/sheng/uefi-sheng',UNIXNU_XNU_ARCH='arm64e',UNIXNU_IOS_VERSION='27.0')
s.run(['python3','scripts/patch-xnu-entry-probe.py',p,'--no-reset'],check=True)
s.run(['python3','scripts/seal-source-crypto-kernel.py',p,'--kernel-args',args],check=True)
report=d/'kernel.macho.crypto-hmac.json'
j=json.loads(report.read_text())
data=p.read_bytes()
i=int(j['code_file_offset'],16)
h=int(j['hmac_file_offset'],16)
assert hmac.digest(bytes(1),data[i:i+j['code_bytes']],'sha256')==data[h:h+32]
assert sha(data)==j['kernel_sha256'] and uid in data
shutil.copyfile(base,fat)
for f in (p,report):
 s.run(['mcopy','-o','-i',fat,f,'::/EFI/UniXNU/Payloads/'+f.name],check=True)
 assert read(fat,'Payloads/'+f.name)==f.read_bytes()
for name in ['unixnu.toml','Payloads/scratch-data.img']+['Payloads/kernel.macho.'+n for n in ('adt','vroot','gpuaddon','trustcache')]:
 assert read(base,name)==read(fat,name)
title=f'Boot ({label})'
assert cfg.count(b'title = "Boot"')==1
updated=cfg.replace(b'title = "Boot"',f'title = "{title}"'.encode())
parsed=tomllib.loads(updated.decode())
assert parsed['entry'][0]['id']==parsed['boot']['default']=='xnu'
assert parsed['entry'][0]['args']==args
menu=d/'menu.toml'
menu.write_bytes(updated)
s.run(['mcopy','-o','-i',fat,menu,'::/EFI/UniXNU/unixnu.toml'],check=True)
rd=d/'p0.rd'
ramdisk.encode(fat,rd)
b=next(P('/mnt/c/SGL/images').glob('*r23-*.img')).read_bytes()
k,n=struct.unpack_from('<II',b,8)
off=4096+((k+4095)//4096)*4096
assert b[:8]==b'ANDROID!' and struct.unpack_from('<I',b,40)[0]==4 and not any(b[off+n:]) and not any(b[1580:1584])
img=bytearray(b[:off])+rd.read_bytes()
struct.pack_into('<I',img,12,rd.stat().st_size)
img+=bytes(-len(img)%4096)
assert len(img)<192*1024**2
check=d/'check.rd'
check.write_bytes(img[off:off+struct.unpack_from('<I',img,12)[0]])
ramdisk.decode(check,d/'roundtrip.fat')
assert (d/'roundtrip.fat').read_bytes()==fat.read_bytes()
assert read(d/'roundtrip.fat','unixnu.toml')==updated
print(title,sha(data))
with out.open('xb') as dest: dest.write(img)
assert out.read_bytes()==img
print(out,len(img),sha(img))

