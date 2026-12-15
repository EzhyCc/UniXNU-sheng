from pathlib import Path
r=Path('/root/sheng/UniXNU')
d=Path('/mnt/c/SGL/快速访问/Documents/ChatGPT/小米pad 6s pro刷macOS/work/P1')
import difflib
changes=[
(r/'patches/xnu-12377/native-4k-bootstrap-capacity.patch','ARM_PGBYTES * 22','ARM_PGBYTES * 48'),
(r/'drivers/DarwinBoot/DarwinBootPkg/Driver/WindowSize.h','0x240000000ULL','0x400000000ULL'),
(r/'scripts/unixnu/devicetree.py','size <= 0x240000000','size <= 0x400000000')]
out=''
for p,a,b in changes:
 s=p.read_text()
 assert s.count(a)==1,(p,s.count(a))
 t=s.replace(a,b)
 out+=''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/'+str(p.relative_to(r)),tofile='b/'+str(p.relative_to(r))))
(d/'memory16-capacity.patch').write_text(out)
print(len(out),d/'memory16-capacity.patch')
