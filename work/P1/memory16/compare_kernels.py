from pathlib import Path
import subprocess, struct, hashlib
basefat='/root/sheng/shared/work/P1/memory16/candidate14/base.fat'
p0=Path('/root/sheng/shared/work/P1/memory16/p0-07.kernel.macho')
if not p0.exists():
    p0.write_bytes(subprocess.check_output(['mcopy','-i',basefat,'::/EFI/UniXNU/Payloads/kernel.macho','-']))
p1=Path('/root/sheng/shared/work/P1/memory16/candidate14/kernel.macho')

def entries(path):
    b=path.read_bytes()
    off=32; out=[]
    assert b[:4]==b'\xcf\xfa\xed\xfe'
    for _ in range(struct.unpack_from('<I',b,16)[0]):
        cmd,size=struct.unpack_from('<II',b,off)
        if cmd==0x80000035:
            pos,si=struct.unpack_from('<QI',b,off+16)
            name=b[off+si:off+size].split(b'\0',1)[0].decode()
            out.append((name,pos))
        off+=size
    return b,out
b0,e0=entries(p0); b1,e1=entries(p1)
n0={n for n,_ in e0}; n1={n for n,_ in e1}
print('P0-07', len(b0), hashlib.sha256(b0).hexdigest(), 'entries', len(e0))
print('P1', len(b1), hashlib.sha256(b1).hexdigest(), 'entries', len(e1))
print('only in P0-07:', sorted(n0-n1))
print('only in P1:', sorted(n1-n0))
print('touch-related P0:', sorted(n for n in n0 if any(x in n.lower() for x in ('touch','novatek','hid','input'))))
print('touch-related P1:', sorted(n for n in n1 if any(x in n.lower() for x in ('touch','novatek','hid','input'))))
