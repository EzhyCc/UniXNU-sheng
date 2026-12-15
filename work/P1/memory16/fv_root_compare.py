from pathlib import Path
import sys, hashlib
sys.path.insert(0, '/root/sheng/dsh-worktrees/EZHY-002-memory14/scripts')
from unixnu import boot_template
for label, path in [('old','/root/sheng/shared/work/P1/memory16/candidate14/SILICIUM_UEFI.fd'),('new','/root/sheng/shared/work/P1/memory16/candidate14-high/SILICIUM_UEFI.fd')]:
    fd=Path(path).read_bytes()
    header,length,files=boot_template.fv_files(fd)
    print(label, 'root files', [(guid, len(file)) for _,guid,file in files])
    for at,guid,file in files:
        print(' ',guid, hashlib.sha256(file).hexdigest())
        try:
            sub= boot_template.fv_files(file)
            print('   inner modules', len(sub[2]))
        except Exception:
            pass
