from pathlib import Path
import shutil,os
d=Path('/root/sheng/p0-work')
old=Path('/root/sheng/uefi-sheng')
new=d/'uefi'
for name in ['Binaries','Common/Mu','Common/Mu_OEM_Sample','Mu_Basecore','Silicium-ACPI','Silicon/Silicium/OpensslPkg/Library/OpensslLib/openssl']:
 p=new/name
 if p.is_symlink(): continue
 p.rmdir()
 p.symlink_to(old/name,target_is_directory=True)
src=Path('/root/sheng/UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/tree/package')
dst=d/'package'
if not dst.exists(): shutil.copytree(src,dst,symlinks=True)
p=dst/'UniXNUPkg/UniXNUPkg.dec'
s=p.read_text()
assert s.count('unixnu.toml')==1
p.write_text(s.replace('unixnu.toml','p0diag.toml'))
print('diagnostic config path installed')
