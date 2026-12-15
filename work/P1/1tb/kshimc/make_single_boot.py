import sys, os, json, hashlib, struct, zlib
from pathlib import Path

BASE = Path(r'C:\SGL\kshimc-build')
sys.path.insert(0, str(BASE / 'kShimC' / 'packer'))
import bootimg, extract, fdt  # noqa: E402

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    bootloader = (BASE / 'p1-bootloader-v4.img').read_bytes()
    ramdisk = (BASE / 'new-1tb.rd').read_bytes()
    orig = bootimg.parse(bootloader)
    print(json.dumps({
        'version': orig['version'],
        'page_size': orig['page_size'],
        'header_size': orig['header_size'],
        'kernel_size': orig['kernel_size'],
        'ramdisk_size': orig['ramdisk_size'],
        'cmdline': orig['cmdline'].decode('utf-8', 'replace'),
    }, indent=2))
    if orig['version'] != 4:
        raise SystemExit('expected P1 bootloader v4')
    kernel = orig['kernel']
    raw, trailing = extract.gunzip(kernel)
    bootimg.assert_raw_arm64_image(raw, 'P1 UEFI BootShim+FD')
    fdt_hit = extract.find_fdt(trailing, at_start=True)
    if not fdt_hit:
        raise SystemExit('P1 DTB not found after gzip stream')
    dtb = trailing[fdt_hit[0]:fdt_hit[0] + fdt_hit[1]]
    tree = fdt.Fdt.parse(dtb)
    bootargs = tree.get('/chosen', 'bootargs')
    kshim_initrd = tree.get('/chosen', 'kshim,initrd-entry')
    print('UEFI raw size', len(raw), 'image_size', hex(struct.unpack_from('<Q', raw, 0x10)[0]))
    print('DTB bytes', len(dtb), 'sha256', sha(dtb))
    print('bootargs', bootargs)
    print('kshim,initrd-entry', kshim_initrd)
    print('ramdisk magic', ramdisk[:8], 'size', len(ramdisk), 'sha256', sha(ramdisk))
    # Confirm the FD inside the P1 loader is the verified highbank FD.
    fd_path = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\memory16\candidate14-high\SILICIUM_UEFI.fd')
    fd = fd_path.read_bytes()
    print('FD match embedded:', raw[0xC0:] == fd, 'FD size', len(fd), 'sha256', sha(fd))
    if raw[0xC0:] != fd:
        raise SystemExit('embedded FD differs from candidate14-high SILICIUM_UEFI.fd')
    # Build a boot v4 image carrying the same kernel and the 1TB ramdisk.
    page = orig['page_size']
    header = bytearray(orig['raw'][:page])
    bootimg.put32(header, 8, len(kernel))
    bootimg.put32(header, 12, len(ramdisk))
    bootimg.put32(header, 20, 1584)
    bootimg.put32(header, 1580, 0)  # no boot signature
    out = bytearray(header)
    out += kernel
    pad = (-len(out)) % page
    if pad:
        out += b'\x00' * pad
    ramdisk_off = len(out)
    out += ramdisk
    pad = (-len(out)) % page
    if pad:
        out += b'\x00' * pad
    out = bytes(out)
    parsed = bootimg.parse(out)
    if parsed['kernel'] != kernel or parsed['ramdisk'] != ramdisk:
        raise SystemExit('single boot image round trip failed')
    (BASE / 'single-macos-16g-455g.img').write_bytes(out)
    report = {
        'output': str(BASE / 'single-macos-16g-455g.img'),
        'size': len(out),
        'sha256': sha(out),
        'kernel_bytes': len(kernel),
        'ramdisk_offset': ramdisk_off,
        'ramdisk_bytes': len(ramdisk),
        'uefi_raw_bytes': len(raw),
        'uefi_image_size': hex(struct.unpack_from('<Q', raw, 0x10)[0]),
        'dtb_bytes': len(dtb),
        'dtb_sha256': sha(dtb),
        'dtb_bootargs': bootargs.decode('utf-8', 'replace') if bootargs is not None else None,
        'dtb_kshim_initrd_entry': kshim_initrd.hex() if kshim_initrd is not None else None,
        'ramdisk_sha256': sha(ramdisk),
        'fd_sha256': sha(fd),
        'fd_match': raw[0xC0:] == fd,
    }
    (BASE / 'single-macos-16g-455g.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
