from pathlib import Path
import subprocess, hashlib, sys, importlib.util
basefat='/root/sheng/shared/work/P1/memory16/candidate14/base.fat'
p0=Path('/root/sheng/shared/work/P1/memory16/p0-07.kernel.adt')
if not p0.exists():
    p0.write_bytes(subprocess.check_output(['mcopy','-i',basefat,'::/EFI/UniXNU/Payloads/kernel.macho.adt','-']))
p1=Path('/root/sheng/shared/work/P1/memory16/candidate14/kernel.macho.adt')
spec=importlib.util.spec_from_file_location('adt','/root/sheng/shared/work/Mi6Spro/scripts/patch_adt.py')
# Correct path if the prior one is absent.
if not Path('/root/sheng/shared/work/Mi6Spro/scripts/patch_adt.py').exists():
    spec=importlib.util.spec_from_file_location('adt','/root/sheng/shared/work/mi6spro/scripts/patch_adt.py')
adt=importlib.util.module_from_spec(spec); spec.loader.exec_module(adt)

def flat(node, path=''):
    name=adt.get_name(node) or '?'
    here=path+'/'+name
    out={}
    for k,v in node['props']:
        out[here+'/'+k]=v
    for c in node['children']:
        out.update(flat(c, here))
    return out
a=flat(adt.parse_node(p0.read_bytes(),0)[0]); b=flat(adt.parse_node(p1.read_bytes(),0)[0])
print('p0',p0.stat().st_size,hashlib.sha256(p0.read_bytes()).hexdigest())
print('p1',p1.stat().st_size,hashlib.sha256(p1.read_bytes()).hexdigest())
keys=sorted(set(a)|set(b))
for k in keys:
    if a.get(k)!=b.get(k):
        print('DIFF',k, 'P0',a.get(k,b'').hex()[:160] if k in a else 'MISSING', 'P1',b.get(k,b'').hex()[:160] if k in b else 'MISSING')
