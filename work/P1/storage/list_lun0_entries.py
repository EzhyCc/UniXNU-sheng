from pathlib import Path
import struct, uuid
p = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\backup-candidates\pad6spro-downgrade\gpt\images\gpt_main0.bin')
b = p.read_bytes()
print('file bytes', len(b), 'first 16', b[:16].hex())
# protective MBR entry 1
mbr = b[:512]
for i in range(4):
    e = mbr[446 + i*16:446 + (i+1)*16]
    if e[:1] != b'\0':
        status = e[0]
        ptype = e[4]
        first, count = struct.unpack_from('<II', e, 8)
        print('MBR entry', i, 'status', hex(status), 'type', hex(ptype), 'first', first, 'count', count)
hdr = b[4096:4096+92]
cur, bak, first, last, ebt, ecount, esize = (
    struct.unpack_from('<Q', hdr, 24)[0],
    struct.unpack_from('<Q', hdr, 32)[0],
    struct.unpack_from('<Q', hdr, 40)[0],
    struct.unpack_from('<Q', hdr, 48)[0],
    struct.unpack_from('<Q', hdr, 72)[0],
    struct.unpack_from('<I', hdr, 80)[0],
    struct.unpack_from('<I', hdr, 84)[0],
)
print('disk_guid', uuid.UUID(bytes_le=hdr[56:72]))
print('cur', cur, 'backup', bak, 'first_usable', first, 'last_usable', last, 'entry_lba', ebt, 'count', ecount, 'entry_size', esize)
array = b[2*4096:2*4096+ecount*esize]
for i in range(ecount):
    e = array[i*esize:(i+1)*esize]
    type_guid = uuid.UUID(bytes_le=e[:16])
    unique = uuid.UUID(bytes_le=e[16:32])
    lba_first, lba_last = struct.unpack_from('<QQ', e, 32)
    attrs = struct.unpack_from('<Q', e, 48)[0]
    name = e[56:128].decode('utf-16le').split('\0',1)[0]
    if type_guid.int == 0 and unique.int == 0 and lba_first == 0 and lba_last == 0 and not name:
        print(f'{i:2d}: EMPTY')
    else:
        print(f'{i:2d}: {name!r} type={type_guid} unique={unique} lba={lba_first}..{lba_last} attrs={attrs}')
print('primary array CRC field', hex(struct.unpack_from('<I', hdr, 88)[0]), 'calc', hex(__import__('zlib').crc32(array) & 0xffffffff))
