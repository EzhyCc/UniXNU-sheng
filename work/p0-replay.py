import os,subprocess as s,shutil,hashlib,pathlib,tomllib,sys,struct
P=pathlib.Path
os.chdir("/root/sheng/UniXNU")
sys.path.insert(0,"scripts")
from unixnu import ramdisk
d=P("/root/sheng/p0-work")
b=next(P("/mnt/c/SGL/images").glob("*r23-*.img")).read_bytes()
k,n=struct.unpack_from("<II",b,8)
off=4096+((k+4095)//4096)*4096
rd=d/"r23.rd"
rd.write_bytes(b[off:off+n])
fat=d/"r23.fat"
if not fat.exists(): ramdisk.decode(rd,fat)
def read(name):return s.check_output(["mtype","-i",fat,"::/EFI/UniXNU/"+name])
sha=lambda b:hashlib.sha256(b).hexdigest()
a=tomllib.loads(read("unixnu.toml").decode())["entry"][0]["args"]
print("original",sha(read("Payloads/kernel.macho")),sha(fat.read_bytes()),flush=True)
p=d/"replay.macho"
shutil.copyfile("/root/run20/extracted/kernel.macho",p)
os.environ.update(UNIXNU_UEFI="/root/sheng/uefi-sheng",UNIXNU_XNU_ARCH="arm64e",UNIXNU_IOS_VERSION="27.0")
s.run(["python3","scripts/patch-xnu-entry-probe.py",p,"--panic-screen","--no-reset"],check=True)
s.run(["python3","scripts/seal-source-crypto-kernel.py",p,"--kernel-args",a],check=True)
print("replay",sha(p.read_bytes()))
