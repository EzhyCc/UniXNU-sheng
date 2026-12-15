import pathlib,sys,subprocess,struct,zlib
sys.path.insert(0,'../UniXNU/scripts')
from unixnu import ramdisk
P=pathlib.Path
seen=set()
for f in [*P('/mnt/c/SGL/images').glob('*.img'),*P('../UniXNU/out/sheng').glob('*/*/boot/boot.img'),*P(sys.argv[1]).glob('sheng-27.3*.img')]:
 try:
  with f.open('rb') as h:
   b=h.read(4096)
   k,r=struct.unpack_from('<II',b,8)
   if b[40]<3:r=struct.unpack_from('<I',b,16)[0]
   h.seek(4096+((k+4095)//4096)*4096)
   d=h.read(r)
  if not d or zlib.crc32(d) in seen:continue
  seen.add(zlib.crc32(d))
  P('scan.rd').write_bytes(d)
  if d.startswith(b'UNXNFAT1'):ramdisk.decode('scan.rd','scan.fat')
  else:P('scan.fat').write_bytes(d)
  print(f.name,*['%08X'%zlib.crc32(subprocess.check_output(['mcopy','-i','scan.fat','::/EFI/UniXNU/'+n,'-'])) for n in ['unixnu.toml','Payloads/kernel.macho']],flush=True)
 except Exception as e:print(str(e)[:90])
