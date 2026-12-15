from pathlib import Path
import hashlib,struct,zlib,subprocess,sys,json,tomllib,tempfile
D=Path(__file__).resolve().parent
sys.path.insert(0,'/root/sheng/UniXNU/scripts')
from unixnu import ramdisk,vendor_boot
sha=lambda b:hashlib.sha256(b).hexdigest()
v=(D.parent/'P0-07-Auto3s-vendor_boot-BB001468.img').read_bytes()
assert sha(v)=='ae98be6925fcfa5a6ee45cd61b557d13e3c8591e2aea4700cbd7b2bb69b422a5'
with tempfile.TemporaryDirectory() as td:
 r=Path(td)/'part.rd'
 r.write_bytes(vendor_boot.parse(v)['ramdisk'])
 f=r.with_suffix('.fat')
 ramdisk.decode(r,f)
 def get(n):return subprocess.check_output(['mcopy','-i',f,'::/EFI/UniXNU/'+n,'-'])
 cfg=tomllib.loads(get('unixnu.toml').decode())
 path=cfg['entry'][0]['path']
 b=get(path)
 j=json.loads(get(path+'.crypto-hmac.json'))
 assert sha(b)==j['kernel_sha256'] and zlib.crc32(b)==0xbb001468
 magic,cpu,sub,typ,num,size=struct.unpack_from('<6I',b)
 assert magic==0xfeedfacf and cpu==0x100000c and sub&255==2 and typ==12
 off=32
 entries=[]
 for _ in range(num):
  cmd,length=struct.unpack_from('<II',b,off)
  assert length>=8 and off+length<=32+size
  if cmd==0x80000035:
   pos,s=struct.unpack_from('<QI',b,off+16)
   assert 32<=s<length and b[pos:pos+4]==b'\xcf\xfa\xed\xfe'
   entries.append(b[off+s:off+length].split(b'\0')[0].decode())
  off+=length
 assert off==32+size and 'com.apple.kernel' in entries
 report=dict(image=sha(v),kernel=sha(b),bytes=len(b),crc32='%08X'%zlib.crc32(b),arch='arm64e',type='MH_FILESET',count=len(entries),entries=entries,boot=cfg['boot'],args=cfg['entry'][0]['args'],markers={k:k.encode() in b for k in ['platform-sleep=1','thermal=1','sheng_thermal_level_probe','sheng_sleep','ShengBattery','ShengAudio','Ath12k','ShengKeyboardCover','NvtTouch']})
 (D/'kernel.json').write_text(json.dumps(report,indent=2))
 print(len(entries),entries[:4],report['markers'])
