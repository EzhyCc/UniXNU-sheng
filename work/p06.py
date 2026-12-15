from pathlib import Path as P
import sys,subprocess as sp,zlib,hashlib,shutil
sys.path.insert(0,'../UniXNU/scripts')
from unixnu import vendor_boot as vb,ramdisk
base=P(sys.argv[1])
src=(base/'vend40/vendor40.img').read_bytes()
v=vb.parse(src)
assert vb.pack(v,v['ramdisk'])[0]==src
def read(img,n):return sp.check_output(['mcopy','-i',img,'::/EFI/UniXNU/'+n,'-'])
cfg=read('vendor40.fat','unixnu.toml')
assert zlib.crc32(cfg)==0x6e74accc
cfg=cfg.replace(b'title = "Boot"',b'title = "P06 K-BB001468"')
P('v06.toml').write_bytes(cfg)
shutil.copyfile('p0.fat','v06.fat')
sp.run(['mcopy','-o','-i','v06.fat','v06.toml','::/EFI/UniXNU/unixnu.toml'],check=True)
ramdisk.encode('v06.fat','v06.rd')
img,_=vb.pack(v,P('v06.rd').read_bytes())
new=vb.parse(img)
assert len(img)==len(src) and new['ramdisk']==P('v06.rd').read_bytes()
ramdisk.decode('v06.rd','v06check.fat')
assert read('v06check.fat','unixnu.toml')==cfg and zlib.crc32(read('v06check.fat','Payloads/kernel.macho'))==0xbb001468
out=base/'P0-06-vendor_boot-BB001468.img'
out.write_bytes(img)
print(len(img),hashlib.sha256(out.read_bytes()).hexdigest())
