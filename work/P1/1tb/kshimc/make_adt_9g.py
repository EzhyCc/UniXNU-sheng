import sys, struct
from pathlib import Path
sys.path.insert(0, r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\mi6spro\scripts')
import patch_adt

def find(node, name):
    for ch in node['children']:
        if patch_adt.get_name(ch) == name:
            return ch
    return None

def get(node, key):
    for k,v in node['props']:
        if k == key: return v
    raise KeyError(key)

def setp(node, key, val):
    for i,(k,v) in enumerate(node['props']):
        if k == key:
            node['props'][i] = (key,val); return
    node['props'].append((key,val))

p1 = Path(r'C:\SGL\kshimc-build\p1.adt').read_bytes()
grp = Path(r'C:\SGL\kshimc-build\group.adt').read_bytes()
p1root, p1end = patch_adt.parse_node(p1, 0)
grproot, grpend = patch_adt.parse_node(grp, 0)
assert p1end == len(p1) and grpend == len(grp)
p1dt = find(p1root, 'device-tree') or p1root
grpdt = find(grproot, 'device-tree') or grproot
p1chosen = find(p1dt, 'chosen')
grpchosen = find(grpdt, 'chosen')
for key in ('darwinboot-memory-size', 'darwinboot-memory-floor', 'darwinboot-memory-outside-kept'):
    setp(p1chosen, key, get(grpchosen, key))
out = patch_adt.serialize_node(p1root)
_, end = patch_adt.parse_node(out, 0)
assert end == len(out)
Path(r'C:\SGL\kshimc-build\p1-9g.adt').write_bytes(out)
print('wrote p1-9g.adt', len(out))
for key in ('darwinboot-memory-size', 'darwinboot-memory-floor', 'darwinboot-memory-outside-kept'):
    print(key, get(p1chosen, key).hex())
