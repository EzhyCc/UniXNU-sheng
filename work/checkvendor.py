import pathlib,sys,zlib,struct,subprocess
sys.path.insert(0,'../UniXNU/scripts')
from unixnu import ramdisk
P=pathlib.Path
for n in ['vendor40','original']:
 b=(P(sys.argv[1])/'vend40'/(n+'.img')).read_bytes()
 size=struct.unpack_from('<I',b,24)[0]
 P(n+'.rd').write_bytes(b[4096:4096+size])
 ramdisk.decode(n+'.rd',n+'.fat')
 for f in ['unixnu.toml','Payloads/kernel.macho']:
  v=subprocess.check_output(['mcopy','-i',n+'.fat','::/EFI/UniXNU/'+f,'-'])
  print(n,f,len(v),hex(zlib.crc32(v)),flush=True)
