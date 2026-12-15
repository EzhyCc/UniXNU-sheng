from pathlib import Path
import difflib
base = Path('/root/sheng/UniXNU')
wt = Path('/root/sheng/dsh-worktrees/EZHY-002-memory14')
files = [
    'patches/xnu-12377/native-4k-bootstrap-capacity.patch',
    'scripts/unixnu/devicetree.py',
    'drivers/DarwinBoot/DarwinBootPkg/Driver/WindowSize.h',
    'drivers/DarwinBoot/Test/window-size.c',
    'drivers/DarwinBoot/Test/make-fixtures.py',
]
out = []
for rel in files:
    a = (base/rel).read_text().splitlines(True)
    b = (wt/rel).read_text().splitlines(True)
    out.extend(difflib.unified_diff(a, b, fromfile='a/'+rel, tofile='b/'+rel, n=3))
dest = Path('/root/sheng/shared/work/P1/memory16/candidate14/source-changes.patch')
dest.write_text(''.join(out))
print(dest, len(out))
