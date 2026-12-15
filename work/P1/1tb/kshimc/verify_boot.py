import sys, json, hashlib
from pathlib import Path
B = Path(r'C:\SGL\kshimc-build')
sys.path.insert(0, str(B / 'kShimC' / 'packer'))
import bootimg, manifest, fdt
img = (B / 'boot_a-kShimC-android-macos-16g-455g.img').read_bytes()
p = bootimg.parse(img)
m = manifest.parse(p['kernel'])
print(json.dumps({
    'image_bytes': len(img),
    'image_sha256': hashlib.sha256(img).hexdigest(),
    'limit_176MiB': 176*1024*1024,
    'under_limit': len(img) <= 176*1024*1024,
    'kernel_size': p['kernel_size'],
    'kernel_header_version': p['version'],
    'entries': [{'name': e['name'], 'type': e['type_name'], 'offset': e['offset'], 'size': e['size'], 'align': e['alignment'], 'flags': e['flag_names']} for e in m['entries']],
    'image_size': m['image_size'],
    'manifest_offset': m['manifest_offset'],
    'manifest_size': m['manifest_size'],
    'shim_offset': m['shim_offset'],
}, indent=2))
for e in m['entries']:
    if e['name'] == 'sheng-dtb':
        dtb = p['kernel'][e['offset']:e['offset']+e['size']]
        tree = fdt.Fdt.parse(dtb)
        print('DTB bootargs:', tree.get('/chosen', 'bootargs'))
        print('DTB kshim,initrd-entry:', tree.get('/chosen', 'kshim,initrd-entry'))
    if e['name'] == 'initrd':
        data = p['kernel'][e['offset']:e['offset']+e['size']]
        print('initrd magic:', data[:8], 'size:', len(data), 'sha256:', hashlib.sha256(data).hexdigest())
