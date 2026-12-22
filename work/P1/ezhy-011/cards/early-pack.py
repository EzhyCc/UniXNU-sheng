"""Repack only the diagnostic BootShim and FD. Keep the authenticated-test FAT and DTB verbatim."""
from pathlib import Path
import hashlib,struct,zlib,gzip,subprocess,tempfile,sys
out=Path(__file__).resolve().parent/'early'
sys.path.insert(0,'UniXNU/scripts')
from unixnu.bootimg import compile_shim
sha=lambda b:hashlib.sha256(b).hexdigest()
def split(b):
    n,r=struct.unpack_from('<II',b,8)
    assert b[:8]==b'ANDROID!' and r==0 and struct.unpack_from('<I',b,40)[0]==4
    assert struct.unpack_from('<I',b,1580)[0]==0
    d=zlib.decompressobj(31)
    a=d.decompress(b[4096:4096+n])
    assert d.eof and len(a)==struct.unpack_from('<Q',a,16)[0]
    return a,d.unused_data
b=(out.parent/'auth/ezhy-011-378121b26b69-offline.img').read_bytes()
assert sha(b)=='378121b26b6923077d4ad5f3b3591038a774de08c53c2da0c51f27bbdd4c3a99'
raw,dt=split(b)
assert sha(raw[336:3146064])=='40b2ff29032914cf9312b1ecead0d06fbf81dc4319d157008d19e102881ea92e'
rd=raw[3146064:]
assert rd.startswith(b'UNXNFAT1')
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    (t/'BootShim').mkdir()
    (t/'board.dtb').write_bytes(dt)
    reg=subprocess.check_output(['fdtget','-tx',t/'board.dtb','/reserved-memory/splash_region','reg']).split()
    assert [int(x,16) for x in reg]==[0,0xb8000000,0,0x2b00000]
    orig=compile_shim(Path('uefi-sheng').resolve(),0xa7100000,3145728,True,t)
    assert len(orig)==336 and orig[:16]==raw[:16] and orig[24:]==raw[24:336]
    s=Path('uefi-sheng/BootShim/BootShim.S').read_text()
    # Based on uefi-sheng/BootShim/BootShimProbe.S. Use scratch registers only.
    s=s.replace('_Start:', '''_Start:
  ldr x12, =0xb8000000
  ldr x13, =3048*4*64
  mov x14, #-1
1:
  stp x14, x14, [x12], #16
  subs x13, x13, #16
  b.ne 1b
  dsb sy
  mrs x12, cntfrq_el0
  lsr x12, x12, #1
  mrs x13, cntpct_el0
2:
  mrs x14, cntpct_el0
  sub x14, x14, x13
  cmp x14, x12
  b.lo 2b
''')
    (t/'BootShim/BootShim.S').write_text(s)
    shim=compile_shim(t,0xa7100000,3145728,True,t)
    assert len(shim)>len(orig) and len(shim)%16==0
    (out/'BootShim.S').write_text(s)
    print('shim',len(shim),'rd',sha(rd),'dt',sha(dt),flush=True)
if '--check' in sys.argv:sys.exit(0)
fd=(out/'SILICIUM_UEFI.fd').read_bytes()
assert len(fd)==3145728 and fd!=raw[336:3146064]
payload=bytearray(shim+fd+rd)
struct.pack_into('<Q',payload,16,len(payload))
body=gzip.compress(payload,mtime=0)+dt
img=bytearray(b[:4096]+body+bytes(-len(body)%4096))
struct.pack_into('<I',img,8,len(body))
assert len(img)<=184549376
check,tail=split(img)
assert tail==dt and check==payload and check[len(shim)+len(fd):]==rd
dest=out/('ezhy-011-early-'+sha(img)[:12]+'.img')
if not dest.exists():dest.write_bytes(img)
assert dest.read_bytes()==img
print(dest.name,len(img),sha(img),'FD',sha(fd))