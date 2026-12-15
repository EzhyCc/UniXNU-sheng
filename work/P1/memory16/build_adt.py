from pathlib import Path
import sys, struct, importlib.util, hashlib
root = Path('/root/sheng/shared/work/P1')
spec = importlib.util.spec_from_file_location('adt', root/'../mi6spro/scripts/patch_adt.py')
adt = importlib.util.module_from_spec(spec); spec.loader.exec_module(adt)
src = root/'candidate/kernel.macho.adt'
out = Path('/root/sheng/shared/work/P1/memory16/candidate14/kernel.macho.adt')
raw = src.read_bytes()
node, end = adt.parse_node(raw, 0)
assert end == len(raw)
changed = {}
def update(tree, key, value):
    for child in [tree] + list(tree['children']):
        for i, (k, v) in enumerate(child['props']):
            if k == key:
                child['props'][i] = (key, value)
                changed[key] = value
                return True
    return False

assert update(node, 'darwinboot-memory-size', struct.pack('<Q', 0x380000000))
assert update(node, 'darwinboot-memory-floor', struct.pack('<Q', 0x880000000))
# Keep the existing 64-slot excluded and 16-slot outside tables and the
# existing conservative outside-kept reservation list from P1/P0-07.
image = adt.serialize_node(node)
assert len(image) == len(raw), (len(raw), len(image))
node2, end2 = adt.parse_node(image, 0)
assert end2 == len(image) == len(raw)
out.write_bytes(image)

def get(tree, key):
    for child in [tree] + list(tree['children']):
        for k, v in child['props']:
            if k == key: return v
    raise KeyError(key)
assert struct.unpack('<Q', get(node2, 'darwinboot-memory-size'))[0] == 0x380000000
assert struct.unpack('<Q', get(node2, 'darwinboot-memory-floor'))[0] == 0x880000000
assert len(get(node2, 'darwinboot-memory-excluded')) == 1024
assert len(get(node2, 'darwinboot-memory-outside')) == 256
assert get(node2, 'product-soc-name').split(b'\0')[0] == b'Qualcomm Snapdragon 8 Gen 2'
kept = struct.unpack('<4Q', get(node2, 'darwinboot-memory-outside-kept'))
assert kept == (0xd0000000, 0x10000, 0x800000000, 0x300000000)
print('ADT', len(image), hashlib.sha256(image).hexdigest(), 'outside_kept', [hex(x) for x in kept])
