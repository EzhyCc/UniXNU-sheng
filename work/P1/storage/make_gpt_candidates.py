from pathlib import Path
import struct
import uuid
import zlib
import json
import hashlib

ROOT = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS')
SRC = ROOT / 'work/P1/backup-candidates/pad6spro-downgrade/gpt/images/gpt_main0.bin'
OUT = ROOT / 'work/P1/storage/gpt-candidate-512giB'
ROLL = ROOT / 'work/P1/storage/gpt-rollback-userdata'
LBA = 4096
# Fastboot reported the current LUN0 userdata partition size in bytes.
USERDATA_BYTES = 0xF2DABBB000
USERDATA_SECTORS = (USERDATA_BYTES + LBA - 1) // LBA
# The production GPT uses 4 reserved sectors for the entry area on each side and
# the backup header immediately after them: backup_header = last_usable + 5.
# This is the value inferred from the stock package and the current fastboot
# userdata size; it remains to be verified against the device's actual GPT.
LAST_USABLE = 3_094_592 + USERDATA_SECTORS - 1
BACKUP_LBA = LAST_USABLE + 5
DISK_SECTORS = BACKUP_LBA + 1
MACOS_SECTORS = 512 * 1024 * 1024 * 1024 // LBA
MACOS_FIRST = LAST_USABLE - MACOS_SECTORS + 1
MACOS_LAST = LAST_USABLE
USERDATA_FIRST = 3_094_592
USERDATA_LAST = MACOS_FIRST - 1
APFS_TYPE = uuid.UUID('7C3457EF-0000-11AA-AA11-00306543ECAC')
MACOS_UNIQUE = uuid.uuid5(uuid.NAMESPACE_URL, 'sheng-1tb-macos-512g-v1')
MACOS_NAME = 'macos'
ENTRY_COUNT = 32
ENTRY_SIZE = 128

base = SRC.read_bytes()
assert len(base) == 6 * LBA
src_hdr = bytearray(base[LBA:LBA + 92])
src_entries = bytearray(base[2 * LBA:2 * LBA + 4 * LBA])
assert len(src_entries) == 4 * LBA
assert all(x == 0 for x in src_entries[ENTRY_COUNT * ENTRY_SIZE:])
disk_guid = bytes(src_hdr[56:72])
assert struct.unpack_from('<I', src_hdr, 80)[0] == ENTRY_COUNT
assert struct.unpack_from('<I', src_hdr, 84)[0] == ENTRY_SIZE


def entries_from_raw(raw):
    out = []
    for i in range(ENTRY_COUNT):
        e = raw[i * ENTRY_SIZE:(i + 1) * ENTRY_SIZE]
        if e[:16] == b'\0' * 16:
            continue
        type_guid = uuid.UUID(bytes_le=e[:16])
        unique = uuid.UUID(bytes_le=e[16:32])
        first, last = struct.unpack_from('<QQ', e, 32)
        attrs = struct.unpack_from('<Q', e, 48)[0]
        name = e[56:128].decode('utf-16le').split('\0', 1)[0]
        out.append((name, type_guid, unique, first, last, attrs, bytes(e)))
    return out


def make_entry(type_guid, unique, first, last, attrs, name):
    e = bytearray(128)
    e[:16] = type_guid.bytes_le
    e[16:32] = unique.bytes_le
    struct.pack_into('<QQ', e, 32, first, last)
    struct.pack_into('<Q', e, 48, attrs)
    enc = name.encode('utf-16le')
    assert len(enc) <= 72
    e[56:56 + len(enc)] = enc
    return bytes(e)


def make_header(template, current, backup, entry_lba, last_usable, entries_crc):
    h = bytearray(template)
    struct.pack_into('<Q', h, 24, current)
    struct.pack_into('<Q', h, 32, backup)
    struct.pack_into('<Q', h, 40, 6)
    struct.pack_into('<Q', h, 48, last_usable)
    struct.pack_into('<Q', h, 72, entry_lba)
    struct.pack_into('<I', h, 80, ENTRY_COUNT)
    struct.pack_into('<I', h, 84, ENTRY_SIZE)
    struct.pack_into('<I', h, 88, entries_crc)
    struct.pack_into('<I', h, 16, 0)
    struct.pack_into('<I', h, 16, zlib.crc32(bytes(h)) & 0xffffffff)
    return bytes(h)


def build(entries, last_usable, backup_lba):
    raw_entries = bytearray(ENTRY_COUNT * ENTRY_SIZE)
    for i, entry in enumerate(entries):
        assert i < ENTRY_COUNT and len(entry) == ENTRY_SIZE
        raw_entries[i * ENTRY_SIZE:(i + 1) * ENTRY_SIZE] = entry
    entries_crc = zlib.crc32(bytes(raw_entries)) & 0xffffffff
    entry_area = bytes(raw_entries) + bytes(3 * LBA)
    prim = make_header(src_hdr, 1, backup_lba, 2, last_usable, entries_crc)
    backup = make_header(src_hdr, backup_lba, 1, last_usable + 1, last_usable, entries_crc)
    main = bytes(LBA) + prim.ljust(LBA, b'\0') + entry_area
    bak = entry_area + backup.ljust(LBA, b'\0')
    both = main + bak
    assert len(main) == 6 * LBA and len(bak) == 5 * LBA and len(both) == 11 * LBA
    return main, bak, both, entries_crc


def validate(main, bak, last_usable, backup_lba, expect_macos):
    def header_crc_ok(block):
        h86 = bytearray(block[:92])
        stored = struct.unpack_from('<I', h86, 16)[0]
        struct.pack_into('<I', h86, 16, 0)
        return (zlib.crc32(bytes(h86)) & 0xffffffff) == stored
    h = struct.unpack_from('<8sIIIIQQQQ16sQIII', main, LBA)
    assert h[0] == b'EFI PART' and h[2] == 92 and h[4] == 0
    assert (h[5], h[6], h[7], h[8]) == (1, backup_lba, 6, last_usable)
    assert header_crc_ok(main[LBA:LBA + 92])
    b = struct.unpack_from('<8sIIIIQQQQ16sQIII', bak, 4 * LBA)
    assert b[0] == b'EFI PART' and b[2] == 92 and b[4] == 0
    assert (b[5], b[6], b[7], b[8]) == (backup_lba, 1, 6, last_usable)
    assert header_crc_ok(bak[4 * LBA:4 * LBA + 92])
    assert h[10] == 2 and b[10] == last_usable + 1
    assert h[11] == b[11] == ENTRY_COUNT and h[12] == b[12] == ENTRY_SIZE
    assert h[13] == b[13] == (zlib.crc32(main[2 * LBA:2 * LBA + ENTRY_COUNT * ENTRY_SIZE]) & 0xffffffff)
    # The 3 padding sectors are not covered by the CRC and must be zero.
    assert all(x == 0 for x in main[2 * LBA + ENTRY_COUNT * ENTRY_SIZE:6 * LBA])
    assert main[2 * LBA:2 * LBA + ENTRY_COUNT * ENTRY_SIZE] == bak[:ENTRY_COUNT * ENTRY_SIZE]
    # Check the partition map against the desired split and non-overlap.
    parts = []
    for i in range(ENTRY_COUNT):
        e = main[2 * LBA + i * ENTRY_SIZE:2 * LBA + (i + 1) * ENTRY_SIZE]
        if e[:16] == b'\0' * 16:
            continue
        t = uuid.UUID(bytes_le=e[:16])
        u = uuid.UUID(bytes_le=e[16:32])
        f, l = struct.unpack_from('<QQ', e, 32)
        name = e[56:128].decode('utf-16le').split('\0', 1)[0]
        parts.append((name, t, u, f, l))
    names = [x[0] for x in parts]
    assert 'userdata' in names
    assert ('macos' in names) == expect_macos
    ud = next(x for x in parts if x[0] == 'userdata')
    expected_ud_last = USERDATA_LAST if expect_macos else last_usable
    assert ud[3] == USERDATA_FIRST and ud[4] == expected_ud_last
    if expect_macos:
        m = next(x for x in parts if x[0] == 'macos')
        assert m[3] == MACOS_FIRST and m[4] == MACOS_LAST and m[1] == APFS_TYPE and m[2] == MACOS_UNIQUE
        assert m[4] - m[3] + 1 == MACOS_SECTORS
        assert ud[4] + 1 == m[3]
    for name, t, u, f, l in parts:
        assert 6 <= f <= l <= last_usable, (name, f, l)
    # No overlapping partitions.
    spans = sorted((x[3], x[4], x[0]) for x in parts)
    for a, b in zip(spans, spans[1:]):
        assert a[1] < b[0], (a, b)
    return parts


# Candidate.
def slots_from_raw(raw):
    slots = []
    for i in range(ENTRY_COUNT):
        e = bytes(raw[i * ENTRY_SIZE:(i + 1) * ENTRY_SIZE])
        slots.append(None if e[:16] == b'\0' * 16 else e)
    return slots

base_entries = slots_from_raw(src_entries)
assert len(base_entries) == ENTRY_COUNT
assert not any(e is not None and e[56:128].decode('utf-16le').split('\0', 1)[0] == MACOS_NAME for e in base_entries)
new_entries = list(base_entries)
# Replace userdata's last LBA while preserving its type/unique GUID/name/attrs.
for i, e in enumerate(new_entries):
    if e is None:
        continue
    arr = bytearray(e)
    name = arr[56:128].decode('utf-16le').split('\0', 1)[0]
    if name == 'userdata':
        struct.pack_into('<Q', arr, 40, USERDATA_LAST)
        new_entries[i] = bytes(arr)
empty = [i for i, e in enumerate(new_entries) if e is None]
assert empty and empty[0] == 29
new_entries[empty[0]] = make_entry(APFS_TYPE, MACOS_UNIQUE, MACOS_FIRST, MACOS_LAST, 0, MACOS_NAME)
# Combine in index order and pad to 32 slots.
cand_entries = [e if e is not None else bytes(ENTRY_SIZE) for e in new_entries]
assert len(cand_entries) == ENTRY_COUNT
main, bak, both, entries_crc = build(cand_entries, LAST_USABLE, BACKUP_LBA)
cand_parts = validate(main, bak, LAST_USABLE, BACKUP_LBA, True)
assert sum(1 for x in cand_parts if x[0] == 'macos') == 1

# Rollback table: no macos, userdata spans all of the current partition.
rb_entries = []
for e in base_entries:
    if e is None:
        rb_entries.append(bytes(ENTRY_SIZE))
        continue
    arr = bytearray(e)
    name = arr[56:128].decode('utf-16le').split('\0', 1)[0]
    if name == 'userdata':
        struct.pack_into('<Q', arr, 32, USERDATA_FIRST)
        struct.pack_into('<Q', arr, 40, LAST_USABLE)
    rb_entries.append(bytes(arr))
assert len(rb_entries) == ENTRY_COUNT
rb_main, rb_bak, rb_both, rb_crc = build(rb_entries, LAST_USABLE, BACKUP_LBA)
validate(rb_main, rb_bak, LAST_USABLE, BACKUP_LBA, False)

for d in (OUT, ROLL):
    d.mkdir(parents=True, exist_ok=True)

def sha(b):
    return hashlib.sha256(b).hexdigest()

(OUT / 'gpt_main0.bin').write_bytes(main)
(OUT / 'gpt_backup0.bin').write_bytes(bak)
(OUT / 'gpt_both0.bin').write_bytes(both)
(ROLL / 'gpt_main0.bin').write_bytes(rb_main)
(ROLL / 'gpt_backup0.bin').write_bytes(rb_bak)
(ROLL / 'gpt_both0.bin').write_bytes(rb_both)

def part_json(parts):
    return [
        dict(name=name, type=str(t), unique=str(u), first_lba=f, last_lba=l,
             sectors=l - f + 1, gib=(l - f + 1) * 4 / 1024 / 1024)
        for name, t, u, f, l in parts
    ]

report = {
    'assumptions': {
        'userdata_bytes_from_fastboot': USERDATA_BYTES,
        'userdata_sectors': USERDATA_SECTORS,
        'backup_header_offset_from_last_usable': 5,
        'backup_header_lba': BACKUP_LBA,
        'total_lun0_sectors_inferred': DISK_SECTORS,
        'note': 'Actual current LUN0 GPT has not been read; backup_header and total sectors are inferred from the stock GPT geometry and the Fastboot userdata size.'
    },
    'geometry': {
        'lba_bytes': LBA, 'first_usable_lba': 6, 'last_usable_lba': LAST_USABLE,
        'userdata_first_lba': USERDATA_FIRST, 'userdata_last_lba': USERDATA_LAST,
        'macos_first_lba': MACOS_FIRST, 'macos_last_lba': MACOS_LAST,
        'macos_sectors': MACOS_SECTORS,
        'macos_gib': MACOS_SECTORS * LBA / 1024**3,
        'userdata_remaining_gib': (USERDATA_LAST - USERDATA_FIRST + 1) * LBA / 1024**3,
        'macos_type_guid': str(APFS_TYPE), 'macos_unique_guid': str(MACOS_UNIQUE),
    },
    'candidate': {
        'main_sha256': sha(main), 'backup_sha256': sha(bak), 'both_sha256': sha(both),
        'entries_crc32': f'0x{entries_crc:08x}',
        'partitions': part_json(cand_parts)
    },
    'rollback': {
        'main_sha256': sha(rb_main), 'backup_sha256': sha(rb_bak), 'both_sha256': sha(rb_both),
        'entries_crc32': f'0x{rb_crc:08x}',
        'partitions': part_json(validate(rb_main, rb_bak, LAST_USABLE, BACKUP_LBA, False))
    },
}
(OUT / 'layout.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
