from pathlib import Path
import sys, importlib.util, struct
p = Path('/root/sheng/shared/work/mi6spro/scripts/patch_adt.py')
spec = importlib.util.spec_from_file_location('adt', p)
adt = importlib.util.module_from_spec(spec); spec.loader.exec_module(adt)
data = Path(sys.argv[1]).read_bytes()
node, end = adt.parse_node(data, 0)
assert end == len(data)

def walk(n, path=''):
    here = path + '/' + (adt.get_name(n) or '?')
    for pn, val in n['props']:
        if pn in ('darwinboot-memory-size','darwinboot-memory-floor','darwinboot-memory-outside-kept','darwinboot-memory-outside','darwinboot-memory-excluded','darwinboot-memory-outside-reserved','product-soc-name','dram-size','dram-base'):
            text = ''
            if pn == 'product-soc-name':
                text = val.split(b'\0',1)[0].decode(errors='replace')
            elif len(val) == 8:
                text = f'u64={struct.unpack("<Q",val)[0]:#x}'
            elif len(val) == 32 and pn == 'darwinboot-memory-outside-kept':
                text = str([hex(x) for x in struct.unpack('<4Q',val)])
            print(f'{here} {pn} len={len(val)} hex={val.hex()} {text}')
    for c in n['children']: walk(c, here)
walk(node)
