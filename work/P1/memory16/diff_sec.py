from pathlib import Path
import sys, subprocess
sys.path.insert(0, '/root/sheng/dsh-worktrees/EZHY-002-memory14/scripts')
from unixnu import boot_template
root=Path('/root/sheng/shared/work/P1/memory16')
guid='9affb503-e643-4141-8b90-17e8588b1d35'
for label in ('candidate14','candidate14-high'):
    fd=(root/label/'SILICIUM_UEFI.fd').read_bytes()
    files={g:f for _,g,f in boot_template.fv_files(fd)[2]}
    file=files[guid]
    pe=None
    for at,kind,content in boot_template.sections(file,24,len(file)):
        if kind==0x10:
            pe=content[4:]
            break
    assert pe and pe[:2]==b'MZ', (label, pe and pe[:2])
    out=root/label/'SEC.efi'
    out.write_bytes(pe)
    subprocess.run(['llvm-objdump','-d','--no-show-raw-insn',str(out)],check=True,stdout=open(root/label/'SEC.asm','w'))
    print(label,len(pe),out)
