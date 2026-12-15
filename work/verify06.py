import sys,pathlib,hashlib,zlib
sys.path.insert(0,'../UniXNU/scripts')
from unixnu import vendor_boot as vb
P=pathlib.Path
w=P(sys.argv[1])
a,b=[vb.parse(p.read_bytes()) for p in (w/'vend40/vendor40.img',w/'P0-06-vendor_boot-BB001468.img')]
for k in ('dtb','bootconfig','vbmeta','ramdisk_address','partition_bytes'):
 assert a[k]==b[k], k
print('layout checks passed', b['partition_bytes'])
assert b['ramdisk']==P('v06.rd').read_bytes() and a['ramdisk']==P('vendor40.rd').read_bytes()
for i in ['p0-vm.macho','p0-02-vm.macho']:
 v=(w/i).read_bytes()
 print(i,len(v),hashlib.sha256(v).hexdigest(),v.find(b'boot_reset_mark_bootloader'))
