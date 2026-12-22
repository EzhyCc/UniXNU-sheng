#!/usr/bin/env python3
"""Build EZHY-011 cherry-blossom launcher + ADT chip name fix.

Base: ezhy-011-cherry-blossom.img (9c2d5913...).
Only change: add /product/product-soc-name to the embedded macOS payload ADT.
All launcher, UEFI, OS4, selector, wallpaper/menu config and DTB bytes are preserved.

Paths can be overridden for another build tree:
  EZHY_BUILD_ROOT   (default /root/sheng/ezhy-010)
  EZHY_CHERRY_DIR   (default: this script's directory)
  EZHY_CHIP_BASE    (default: <cherry dir>/ezhy-011-cherry-blossom.img)
  EZHY_CHIP_OUT     (default: <cherry dir>/ezhy-011-cherry-blossom-chipname.img)
  EZHY_KSHIM_PACKER (only used if ../outer-menu/source/packer is absent)
"""
import gzip
import hashlib
import json
import os
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
packer = HERE.parent / 'outer-menu/source/packer'
if not packer.is_dir():
    packer = pathlib.Path(os.environ.get('EZHY_KSHIM_PACKER', '/mnt/c/SGL/kshimc-build/kShimC/packer'))
sys.path.insert(0, str(packer))
import bootimg

ROOT = pathlib.Path(os.environ.get('EZHY_BUILD_ROOT', '/root/sheng/ezhy-010'))
sys.path.insert(0, str(ROOT / 'UniXNU/scripts'))
from unixnu import ramdisk

WIN = pathlib.Path(os.environ.get('EZHY_CHERRY_DIR', str(HERE)))
SRC = pathlib.Path(os.environ.get('EZHY_CHIP_BASE', str(WIN / 'ezhy-011-cherry-blossom.img')))
OUT = pathlib.Path(os.environ.get('EZHY_CHIP_OUT', str(WIN / 'ezhy-011-cherry-blossom-chipname.img')))
SOC = 'Qualcomm Snapdragon 8 Gen 2'
ADT_NAME = 'kernel.macho.adt'
BASE_SHA = '9c2d5913891335586fcae78d164425bffb318cabe0df17c4216a28a1052e56b3'
FD_OFFSET = 336
RD_OFFSET = FD_OFFSET + 3 * 1024 * 1024
BUDGET = 176 * 1024 * 1024
CHERRY_STOCK_SHA = 'e6aa3b8fce9fa2c3090e98892091e63e59ac91190cc7d0a1ff75e5ae056126ae'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def align_up(v, a):
    return (v + a - 1) // a * a


# ---------- ADT ----------
def parse_node(buf, off):
    nprops, nchild = struct.unpack_from('<II', buf, off)
    off += 8
    props = []
    for _ in range(nprops):
        name = buf[off:off + 32].split(b'\x00', 1)[0].decode('ascii')
        plen = struct.unpack_from('<I', buf, off + 32)[0]
        off += 36
        pval = buf[off:off + plen]
        off += (plen + 3) & ~3
        props.append((name, pval))
    children = []
    for _ in range(nchild):
        ch, off = parse_node(buf, off)
        children.append(ch)
    return {'props': props, 'children': children}, off


def serialize_node(node):
    out = bytearray()
    out += struct.pack('<II', len(node['props']), len(node['children']))
    for name, val in node['props']:
        nb = name.encode('ascii')
        assert len(nb) < 32
        out += nb + b'\x00' * (32 - len(nb))
        out += struct.pack('<I', len(val)) + val
        out += b'\x00' * ((-len(val)) & 3)
    for ch in node['children']:
        out += serialize_node(ch)
    return bytes(out)


def get_name(node):
    for k, v in node['props']:
        if k == 'name':
            return v.split(b'\x00', 1)[0].decode('ascii')
    return ''


def get_prop(node, key):
    for k, v in node['props']:
        if k == key:
            return v
    return None


def set_prop(node, key, val):
    for i, (k, _) in enumerate(node['props']):
        if k == key:
            node['props'][i] = (key, val)
            return
    node['props'].append((key, val))


def walk_find(node, name):
    if get_name(node) == name:
        return node
    for c in node['children']:
        r = walk_find(c, name)
        if r is not None:
            return r
    return None


def compare_nodes(a, b, path=''):
    diffs = []
    an, bn = get_name(a), get_name(b)
    if an != bn:
        diffs.append((path + '/' + an, 'node-name', an, bn))
    if a['props'] != b['props']:
        ap, bp = dict(a['props']), dict(b['props'])
        for k in sorted(set(ap) | set(bp)):
            if ap.get(k) != bp.get(k):
                diffs.append((path + '/' + an, k, ap.get(k), bp.get(k)))
    if len(a['children']) != len(b['children']):
        diffs.append((path + '/' + an, 'child-count', len(a['children']), len(b['children'])))
    for ac, bc in zip(a['children'], b['children']):
        diffs.extend(compare_nodes(ac, bc, path + '/' + an))
    return diffs


# ---------- FAT32 ----------
class Fat:
    def __init__(self, img):
        self.img = img
        self.bps = struct.unpack_from('<H', img, 11)[0]
        self.spc = img[13]
        self.reserved = struct.unpack_from('<H', img, 14)[0]
        self.nfats = img[16]
        self.spf = struct.unpack_from('<I', img, 36)[0]
        self.rootclus = struct.unpack_from('<I', img, 44)[0]
        self.fat_off = self.reserved * self.bps
        self.data_start = (self.reserved + self.nfats * self.spf) * self.bps
        self.cluster_size = self.bps * self.spc
        assert self.cluster_size == 2048

    def chain(self, first):
        out, seen, c = [], set(), first
        while 2 <= c < 0x0FFFFFF8:
            assert c not in seen
            seen.add(c)
            out.append(c)
            c = struct.unpack_from('<I', self.img, self.fat_off + c * 4)[0] & 0x0FFFFFFF
        return out

    def cluster_off(self, c):
        return self.data_start + (c - 2) * self.cluster_size

    def entries(self, dir_clus):
        lfn = []
        for c in self.chain(dir_clus):
            base = self.cluster_off(c)
            for i in range(self.cluster_size // 32):
                eoff = base + i * 32
                e = self.img[eoff:eoff + 32]
                if e[0] == 0:
                    return
                if e[0] == 0xE5:
                    lfn = []
                    continue
                attr = e[11]
                if attr == 0x0F:
                    lfn.append(e)
                    continue
                name8 = e[:8].decode('ascii', 'replace').strip()
                ext3 = e[8:11].decode('ascii', 'replace').strip()
                if lfn:
                    parts = []
                    for le in reversed(lfn):
                        chars = le[1:11] + le[14:26] + le[28:32]
                        parts.append(chars.decode('utf-16le', 'replace'))
                    name = ''.join(parts).split('\x00')[0]
                    lfn = []
                else:
                    name = name8 + ('.' + ext3 if ext3 else '')
                first = (struct.unpack_from('<H', e, 20)[0] << 16) | struct.unpack_from('<H', e, 26)[0]
                size = struct.unpack_from('<I', e, 28)[0]
                yield name, attr, first, size, eoff

    def find_path(self, parts):
        clus, result = self.rootclus, None
        for idx, part in enumerate(parts):
            found = None
            for name, attr, first, size, eoff in self.entries(clus):
                if name.lower() == part.lower():
                    found = (attr, first, size, eoff)
                    break
            assert found is not None, '/'.join(parts[:idx + 1])
            attr, first, size, eoff = found
            if idx == len(parts) - 1:
                result = (first, size, eoff)
            else:
                assert attr & 0x10
                clus = first
        return result

    def read(self, first, size):
        return b''.join(self.img[self.cluster_off(c):self.cluster_off(c) + self.cluster_size]
                        for c in self.chain(first))[:size]


def main():
    base = SRC.read_bytes()
    assert sha(base) == BASE_SHA
    boot = bootimg.parse(base)
    assert boot['version'] == 4 and boot['signature_size'] == 0 and boot['ramdisk_size'] == 0
    ker = boot['kernel']
    dec = zlib.decompressobj(31)
    raw = bytearray(dec.decompress(ker))
    assert dec.eof
    dtb = dec.unused_data
    assert dtb[:4] == b'\xd0\x0d\xfe\xed'
    assert struct.unpack_from('>I', dtb, 4)[0] == len(dtb)
    print('raw', len(raw), 'dtb', len(dtb), 'outer_size', len(base))
    assert len(raw) % (2 * 1024 * 1024) == 0
    assert struct.unpack_from('<Q', raw, 16)[0] == len(raw)
    anchor = struct.unpack_from('<Q', raw, 0x30)[0]
    print('anchor', anchor)
    initrd_start = anchor + RD_OFFSET
    assert raw[initrd_start:initrd_start + 8] == b'UNXNFAT1'
    magic, fat_size, chunk, count = struct.unpack_from('<8sQII', raw, initrd_start)
    assert magic == b'UNXNFAT1' and fat_size == 256 * 1024 * 1024 and chunk == 1024 * 1024 and count == 256
    table = [struct.unpack_from('<II', raw, initrd_start + 24 + 8 * k) for k in range(count)]
    initrd_end = initrd_start + max(o + l for o, l in table)
    old_initrd = bytes(raw[initrd_start:initrd_end])
    print('initrd', initrd_start, initrd_end, len(old_initrd), sha(old_initrd))

    # Combined macOS region (header 336 + FD 3MiB + initrd) must be 4096-aligned.
    combined_start = anchor
    chain_prefix = bytes(raw[anchor:initrd_start])
    assert len(chain_prefix) == RD_OFFSET
    print('combined old size field', struct.unpack_from('<Q', raw, anchor + 16)[0])
    combined_end = anchor + struct.unpack_from('<Q', raw, anchor + 16)[0]
    print('combined_end', combined_end, 'expected pad after initrd', combined_end - initrd_end)
    assert combined_end - initrd_end == (-initrd_end) % 4096
    assert not any(raw[initrd_end:combined_end])
    assert not any(raw[combined_end:len(raw)])

    # Decode initrd -> payload FAT.
    ip = ROOT / 'cherry-old-initrd.bin'
    ip.write_bytes(old_initrd)
    fp = ROOT / 'cherry-old-payload.fat'
    ramdisk.decode(ip, fp, ROOT / 'UniXNU')
    old_payload = bytearray(fp.read_bytes())
    assert len(old_payload) == 268435456
    print('old payload sha', sha(old_payload))

    fat = Fat(old_payload)
    parts = ['EFI', 'UniXNU', 'Payloads', ADT_NAME]
    adt_first, adt_size, adt_entry_off = fat.find_path(parts)
    old_adt = fat.read(adt_first, adt_size)
    assert sha(old_adt) == '850c89e7513ebc12672033084b5366d0dac8af48afb7f80c00a6f7407d288dcc'
    assert len(old_adt) == 19328
    chain = fat.chain(adt_first)
    adt_off = fat.cluster_off(adt_first)
    capacity = len(chain) * fat.cluster_size

    root, end = parse_node(old_adt, 0)
    assert end == len(old_adt) and serialize_node(root) == old_adt
    old_tree, _ = parse_node(old_adt, 0)
    product = walk_find(root, 'product')
    assert product is not None and get_prop(product, 'product-soc-name') is None
    set_prop(product, 'product-soc-name', SOC.encode('ascii') + b'\x00')
    new_adt = serialize_node(root)
    new_root, end2 = parse_node(new_adt, 0)
    assert end2 == len(new_adt) and serialize_node(new_root) == new_adt
    assert len(new_adt) == len(old_adt) + 64
    assert len(new_adt) <= capacity
    diffs = compare_nodes(old_tree, new_root)
    assert len(diffs) == 1 and diffs[0][1] == 'product-soc-name' and diffs[0][0].endswith('/product'), diffs
    print('ADT diff:', diffs)

    new_payload = bytearray(old_payload)
    new_payload[adt_off:adt_off + len(new_adt)] = new_adt
    new_payload[adt_off + len(new_adt):adt_off + capacity] = b'\x00' * (capacity - len(new_adt))
    struct.pack_into('<I', new_payload, adt_entry_off + 28, len(new_adt))
    changed = [i for i in range(len(old_payload)) if old_payload[i] != new_payload[i]]
    allowed = set(range(adt_off, adt_off + capacity)) | set(range(adt_entry_off + 28, adt_entry_off + 32))
    assert set(changed) <= allowed
    fat2 = Fat(new_payload)
    assert fat2.read(*fat2.find_path(parts)[:2]) == new_adt
    # Menu config must be byte-identical.
    menu_path = ['EFI', 'UniXNU', 'unixnu.toml']
    f_old = Fat(old_payload)
    o = f_old.read(*f_old.find_path(menu_path)[:2])
    n = fat2.read(*fat2.find_path(menu_path)[:2])
    assert o == n
    old_menu_sha = sha(o)
    new_payload_path = ROOT / 'cherry-new-payload.fat'
    new_payload_path.write_bytes(new_payload)
    print('new payload sha', sha(new_payload), 'menu sha', old_menu_sha)

    # Re-encode initrd.
    new_initrd_path = ROOT / 'cherry-new-initrd.bin'
    ramdisk.encode(new_payload_path, new_initrd_path, ROOT / 'UniXNU')
    new_initrd = new_initrd_path.read_bytes()
    print('new initrd', len(new_initrd), sha(new_initrd))
    rt = ROOT / 'cherry-rt.fat'
    ramdisk.decode(new_initrd_path, rt, ROOT / 'UniXNU')
    assert sha(rt.read_bytes()) == sha(new_payload)

    # Rebuild combined macOS region.
    combined = bytearray(chain_prefix + new_initrd)
    combined += b'\x00' * (-len(combined) % 4096)
    struct.pack_into('<Q', combined, 16, len(combined))
    print('new combined size', len(combined))
    new_raw = bytearray(raw[:anchor]) + combined
    new_raw += b'\x00' * (-len(new_raw) % (2 * 1024 * 1024))
    assert len(new_raw) + 4096 <= BUDGET
    struct.pack_into('<Q', new_raw, 16, len(new_raw))
    # Verify unchanged logical regions.
    assert new_raw[:anchor] == raw[:anchor]
    assert new_raw[anchor:initrd_start] == raw[anchor:initrd_start]
    new_initrd_start = initrd_start
    assert new_raw[new_initrd_start:new_initrd_start + len(new_initrd)] == new_initrd
    assert new_raw[new_initrd_start + len(new_initrd):anchor + len(combined)] == b'\x00' * (anchor + len(combined) - new_initrd_start - len(new_initrd))
    assert new_raw[anchor + 16:anchor + 24] == struct.pack('<Q', len(combined))
    # Ensure raw size field changed only if length changed.
    print('new raw', len(new_raw))

    # New gzip + dtb tail + outer boot image.
    stream = gzip.compress(bytes(new_raw), compresslevel=3, mtime=0) + dtb
    result = bootimg.build(boot, stream)
    assert len(result) <= BUDGET
    # Re-verify from resulting image.
    check = bootimg.parse(result)
    d2 = zlib.decompressobj(31)
    raw2 = d2.decompress(check['kernel'])
    assert d2.eof and d2.unused_data == dtb
    assert raw2 == new_raw
    assert check['version'] == 4 and check['signature_size'] == 0 and check['ramdisk_size'] == 0
    assert check['kernel'][:4] == ker[:4]
    # initrd in final raw
    t2 = [struct.unpack_from('<II', raw2, initrd_start + 24 + 8 * k) for k in range(count)]
    assert raw2[initrd_start:initrd_start + len(new_initrd)] == new_initrd
    # Stock body after selector / FD / DTB unchanged; already asserted prefix.
    assert sha(dtb) == sha(d2.unused_data)
    # menu in final payload
    ip2 = ROOT / 'cherry-final-initrd.bin'
    ip2.write_bytes(raw2[initrd_start:initrd_start + len(new_initrd)])
    fp2 = ROOT / 'cherry-final-payload.fat'
    ramdisk.decode(ip2, fp2, ROOT / 'UniXNU')
    fat3 = Fat(fp2.read_bytes())
    adt3 = fat3.read(*fat3.find_path(parts)[:2])
    assert adt3 == new_adt
    menu3 = fat3.read(*fat3.find_path(menu_path)[:2])
    assert menu3 == o == n

    OUT.write_bytes(result)
    reps = {
        'file': OUT.name,
        'size': len(result),
        'sha256': sha(result),
        'base': SRC.name,
        'base_sha256': BASE_SHA,
        'base_size': len(base),
        'free_in_176MiB': BUDGET - len(result),
        'selector_and_stock_body_identical': new_raw[:anchor] == raw[:anchor],
        'uefi_fd_identical': new_raw[anchor:initrd_start] == raw[anchor:initrd_start],
        'dtb_sha256': sha(dtb),
        'dtb_identical': True,
        'launcher_menu_config_sha256': old_menu_sha,
        'launcher_menu_config_identical': True,
        'macos_payload_sha256': sha(new_payload),
        'initrd_size': len(new_initrd),
        'initrd_sha256': sha(new_initrd),
        'embedded_macos_offset': anchor,
        'selector_size': 368,
        'expanded_kernel_size': len(new_raw),
        'adt': {
            'old_size': len(old_adt),
            'new_size': len(new_adt),
            'old_sha256': sha(old_adt),
            'new_sha256': sha(new_adt),
            'added': {'/product/product-soc-name': SOC},
        },
        'checks': {
            'base_sha256': sha(base),
            'new_image_sha256': sha(result),
            'outer_gzip_roundtrip': True,
            'adt_only_diff': True,
            'payload_other_bytes_unchanged': True,
            'menu_config_unchanged': True,
            'stock_and_selector_unchanged': True,
            'uefi_fd_unchanged': True,
            'dtb_unchanged': True,
        },
    }
    (WIN / 'ezhy-011-cherry-blossom-chipname.verification.json').write_text(
        json.dumps(reps, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (WIN / 'ezhy-011-cherry-blossom-chipname.adt').write_bytes(new_adt)
    print(json.dumps(reps, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
