import sys, json, hashlib, struct
from pathlib import Path
BASE = Path(r'C:\SGL\kshimc-build')
sys.path.insert(0, str(BASE / 'kShimC' / 'packer'))
import bootimg, extract, fdt

def sha(b): return hashlib.sha256(b).hexdigest()

def main(loader_path, ramdisk_path, out_path):
    loader = Path(loader_path).read_bytes()
    ramdisk = Path(ramdisk_path).read_bytes()
    orig = bootimg.parse(loader)
    if orig['version'] != 4 or orig['ramdisk_size'] != 0:
        raise SystemExit('expected P1 v4 loader with empty ramdisk')
    kernel = orig['kernel']
    raw, trailing = extract.gunzip(kernel)
    bootimg.assert_raw_arm64_image(raw, 'P1 UEFI BootShim+FD')
    fdt_hit = extract.find_fdt(trailing, at_start=True)
    if not fdt_hit:
        raise SystemExit('P1 DTB not found')
    dtb = trailing[fdt_hit[0]:fdt_hit[0]+fdt_hit[1]]
    fd = (BASE / 'SILICIUM_UEFI.fd').read_bytes()
    if raw[0xC0:] != fd:
        raise SystemExit('embedded FD differs from candidate14-high')
    tree = fdt.Fdt.parse(dtb)
    page = orig['page_size']
    header = bytearray(orig['raw'][:page])
    bootimg.put32(header, 8, len(kernel))
    bootimg.put32(header, 12, len(ramdisk))
    bootimg.put32(header, 20, 1584)
    bootimg.put32(header, 1580, 0)
    out = bytearray(header) + kernel
    out += b'\x00' * ((-len(out)) % page)
    ramdisk_off = len(out)
    out += ramdisk
    out += b'\x00' * ((-len(out)) % page)
    out = bytes(out)
    p = bootimg.parse(out)
    if p['kernel'] != kernel or p['ramdisk'] != ramdisk:
        raise SystemExit('single boot round trip failed')
    out_path = Path(out_path)
    out_path.write_bytes(out)
    report = {
        'output': str(out_path), 'size': len(out), 'sha256': sha(out),
        'kernel_bytes': len(kernel), 'ramdisk_bytes': len(ramdisk),
        'ramdisk_offset': ramdisk_off, 'ramdisk_sha256': sha(ramdisk),
        'dtb_bytes': len(dtb), 'dtb_sha256': sha(dtb),
        'dtb_bootargs': tree.get('/chosen', 'bootargs').decode('utf-8','replace'),
        'fd_sha256': sha(fd), 'fd_match': True,
    }
    out_path.with_suffix('.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
