import sys,struct,hashlib
from pathlib import Path
sys.path.insert(0,'/root/sheng/UniXNU/scripts')
from unixnu import ramdisk
d=Path('/root/sheng/p0-work/reader')
ramdisk.encode(d/'payload.img',d/'payload.rd','/root/sheng/uefi-sheng')
b=Path('/mnt/c/SGL/images/sheng-27.3-r23-uefi16g-packed.img').read_bytes()
k,n=struct.unpack_from('<II',b,8)
o=4096+(k+4095)//4096*4096
assert b[:8]==b'ANDROID!' and struct.unpack_from('<I',b,40)[0]==4 and not any(b[o+n:])
a=bytearray(b[:o])+bytearray((d/'payload.rd').read_bytes())
struct.pack_into('<I',a,12,(d/'payload.rd').stat().st_size)
a+=bytes(-len(a)%4096)
(d/'test.rd').write_bytes(a[o:o+struct.unpack_from('<I',a,12)[0]])
ramdisk.decode(d/'test.rd',d/'test.fat')
assert (d/'test.fat').read_bytes()==(d/'payload.img').read_bytes()
p=Path('work/sheng-P0-Diag-reader.img')
with p.open('xb') as f:f.write(a)
print(len(a),hashlib.sha256(a).hexdigest())
