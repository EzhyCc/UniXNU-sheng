from pathlib import Path
import hashlib,struct,gzip,zlib,sys,subprocess,shutil,tempfile,tomllib
out=Path(__file__).resolve().parent
sys.path.insert(0,'UniXNU/scripts')
from unixnu import ramdisk
sha=lambda b:hashlib.sha256(b).hexdigest()
stock=Path('/mnt/c/SGL/kshimc-build/os4-stock-boot.img').read_bytes()
assert sha(stock)=='e6aa3b8fce9fa2c3090e98892091e63e59ac91190cc7d0a1ff75e5ae056126ae'
kernel=stock[4096:4096+47442432]
assert kernel[:2]==b'MZ' and kernel[64:70]==b'PE\0\0d\xaa'
src=Path('ezhy-010-single.img').read_bytes()
assert sha(src)=='7ca9a4c80547b0189f897166d68ee85fa1601ad5b28e50d7e4f4e7e2c75e56e7'
def unpack(b):
    n=struct.unpack_from('<I',b,8)[0]
    d=zlib.decompressobj(31)
    raw=d.decompress(b[4096:4096+n])
    assert d.eof and len(raw)==struct.unpack_from('<Q',raw,16)[0]
    return raw,d.unused_data
raw,dt=unpack(src)
assert raw[3146064:3146072]==b'UNXNFAT1'
tools=['uefi-sheng','UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/tree']
with tempfile.TemporaryDirectory(dir='../ezhy-011') as folder:
    t=Path(folder)
    fat=t/'fat'
    rd=t/'rd'
    rd.write_bytes(raw[3146064:])
    ramdisk.decode(rd,fat,*tools)
    assert sha(fat.read_bytes())==sha(Path('vm/payload/payload.img').read_bytes())
    def copy(a,b):
        subprocess.run(['mcopy','-o','-i',fat,a,b],check=True)
    cfg='::/EFI/UniXNU/unixnu.toml'
    android='::/EFI/UniXNU/Payloads/android.efi'
    copy(cfg,t/'old')
    old=(t/'old').read_text()
    head,xnu,install,restart,shutdown=old.split('[[entry]]')
    menu=head.replace('timeout = 1','timeout = 15').replace('default = "xnu"','default = "android"')+'''
[ui]
theme = "oc-like"

[[entry]]
id = "android"
title = "HyperOS"
type = "linux"
path = "Payloads/android.efi"
dtb = "firmware"

[[entry]]'''+xnu.replace('title = "Boot"','title = "macOS"')+'[[entry]]'+restart+'[[entry]]'+shutdown
    obj=tomllib.loads(menu)
    assert [e['id'] for e in obj['entry']]==['android','xnu','reset','shutdown']
    assert obj['boot']==dict(timeout=15,default='android') and 'data-reset' not in menu
    assert obj['entry'][1]==dict(tomllib.loads(old)['entry'][0],title='macOS')
    (t/'menu').write_text(menu)
    (t/'kernel').write_bytes(kernel)
    copy(t/'menu',cfg)
    copy(t/'kernel',android)
    ramdisk.encode(fat,rd,*tools)
    fd=(out/'SILICIUM_UEFI.fd').read_bytes()
    assert len(fd)==3145728 and fd!=raw[336:3146064]
    payload=bytearray(raw[:336]+fd+rd.read_bytes()+bytes(-rd.stat().st_size%4096))
    struct.pack_into('<Q',payload,16,len(payload))
    body=gzip.compress(payload,mtime=0)+dt
    img=bytearray(src[:4096]+body+bytes(-len(body)%4096))
    struct.pack_into('<I',img,8,len(body))
    # Drop stale v4 signature like the validated split.py packaging path.
    struct.pack_into('<I',img,1580,0)
    assert len(img)<=184549376 and struct.unpack_from('<I',img,1580)[0]==0
    check,tail=unpack(img)
    assert check==payload and tail==dt
    rd.write_bytes(check[3146064:])
    before=sha(fat.read_bytes())
    ramdisk.decode(rd,t/'decoded',*tools)
    fat=t/'decoded'
    assert sha(fat.read_bytes())==before
    copy(android,t/'back')
    copy(cfg,t/'config')
    assert (t/'back').read_bytes()==kernel and (t/'config').read_text()==menu
    dest=out/('ezhy-011-'+sha(img)[:12]+'-offline.img')
    if not dest.exists(): dest.write_bytes(img)
    assert dest.read_bytes()==img
    print(dest.name,len(img),sha(img),'FD',sha(fd),'FAT',before,'Android',sha(kernel))

