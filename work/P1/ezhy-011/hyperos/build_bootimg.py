#!/usr/bin/env python3
import argparse
import hashlib
import struct
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
import patch_dualboot as pd

parser = argparse.ArgumentParser()
parser.add_argument('--stock', required=True)
parser.add_argument('--shim', required=True)
parser.add_argument('--fd', required=True)
parser.add_argument('--rd', required=True)
parser.add_argument('--out', required=True)
args = parser.parse_args()

stock = Path(args.stock).read_bytes()
shim = Path(args.shim).read_bytes()
fd = Path(args.fd).read_bytes()
rd = Path(args.rd).read_bytes()

db, was_update = pd.patch_boot_bytes(stock, shim, fd, part_bytes=pd.MAX_BOOT_SIZE)
assert not was_update
orig_ksz = struct.unpack_from('<I', db, 8)[0]
assert struct.unpack_from('<I', db, 12)[0] == 0, 'stock ramdisk must stay empty'
rd_pad = rd + b'\x00' * ((-len(rd)) % 4096)
base_bytes = db[:4096 + orig_ksz]
new_total = orig_ksz + len(rd_pad)
if new_total > 176 * 1024 * 1024:
    raise SystemExit(f'new kernel payload {new_total} exceeds 176 MiB')
out = bytearray(base_bytes)
out[8:12] = struct.pack('<I', new_total)
# update the Linux Image image_size field (header text_offset block) to cover payload
img_sz = struct.unpack_from('<Q', out, 4096 + 0x10)[0]
new_img_sz = max(img_sz, new_total)
new_img_sz = (new_img_sz + (2 * 1024 * 1024 - 1)) & ~(2 * 1024 * 1024 - 1)
struct.pack_into('<Q', out, 4096 + 0x10, new_img_sz)
out += rd_pad
# clear stale v4 sig size
struct.pack_into('<I', out, 1580, 0)
assert len(out) == 4096 + new_total
out = bytes(out)
Path(args.out).write_bytes(out)
print('out', args.out, len(out), hashlib.sha256(out).hexdigest())
print('kernel_size', new_total, 'payload_rd', len(rd), 'image_size', hex(new_img_sz))
print('shim len', len(shim), 'fd len', len(fd))
