from pathlib import Path
import sys,hashlib,subprocess as sp,json,tomllib,hmac
d=Path(__file__).resolve().parent
sys.path.insert(0,'/root/sheng/UniXNU/scripts')
from unixnu import vendor_boot,ramdisk
p=d/'P1-01-Chip48-vendor_boot-39612E4C.img'
b=p.read_bytes();v=vendor_boot.parse(b)
assert v['ramdisk']==(d/'candidate/new.rd').read_bytes()
ramdisk.decode(d/'candidate/new.rd',d/'candidate/verified.fat')
assert (d/'candidate/verified.fat').read_bytes()==(d/'candidate/new.fat').read_bytes()
read=lambda n:sp.check_output(['mcopy','-i',str(d/'candidate/verified.fat'),'::/EFI/UniXNU/'+n,'-'])
cfg=tomllib.loads(read('unixnu.toml').decode())
assert cfg['entry'][0]['title']=='P1-01 Chip48 K-39612E4C'
assert cfg['boot']['timeout']==3
k=read('Payloads/kernel.macho');j=json.loads(read('Payloads/kernel.macho.crypto-hmac.json'))
assert hashlib.sha256(k).hexdigest()==j['kernel_sha256']
i=int(j['code_file_offset'],16);h=int(j['hmac_file_offset'],16)
assert hmac.digest(bytes(1),k[i:i+j['code_bytes']],'sha256')==k[h:h+32]
assert b'Qualcomm Snapdragon 8 Gen 2\0' in read('Payloads/kernel.macho.adt')
print('PASS: vendor_boot parse, ramdisk roundtrip, menu, kernel SHA256/HMAC, SoC ADT')
