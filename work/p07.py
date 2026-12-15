from pathlib import Path as P
import sys,hashlib,zlib,subprocess as sp,tomllib,shutil
sys.path.insert(0,'../UniXNU/scripts')
from unixnu import vendor_boot as vb,ramdisk
base=P(sys.argv[1])
src=(base/'P0-06-vendor_boot-BB001468.img').read_bytes()
assert hashlib.sha256(src).hexdigest()=='784a5fe95b9c01aa3736748e5a0bd4c53abfb894babc178644076205533712be'
v=vb.parse(src)
assert v['ramdisk']==P('v06.rd').read_bytes()
def read(img,n):return sp.check_output(['mcopy','-i',img,'::/EFI/UniXNU/'+n,'-'])
cfg=read('v06check.fat','unixnu.toml').replace(b'timeout = -1',b'timeout = 3').replace(b'P06 K-',b'P07 K-')
c=tomllib.loads(cfg.decode())
assert c['boot']['timeout']==3 and c['boot']['default']==c['entry'][0]['id']=='xnu'
P('v07.toml').write_bytes(cfg)
shutil.copyfile('v06check.fat','v07.fat')
sp.run(['mcopy','-o','-i','v07.fat','v07.toml','::/EFI/UniXNU/unixnu.toml'],check=True)
ramdisk.encode('v07.fat','v07.rd')
img,_=vb.pack(v,P('v07.rd').read_bytes())
new=vb.parse(img)
assert len(img)==len(src) and new['ramdisk']==P('v07.rd').read_bytes()
ramdisk.decode('v07.rd','v07check.fat')
assert P('v07check.fat').read_bytes()==P('v07.fat').read_bytes()
assert read('v07check.fat','unixnu.toml')==cfg and zlib.crc32(read('v07check.fat','Payloads/kernel.macho'))==0xbb001468
out=base/'P0-07-Auto3s-vendor_boot-BB001468.img'
out.write_bytes(img)
print(len(img),hashlib.sha256(out.read_bytes()).hexdigest())
