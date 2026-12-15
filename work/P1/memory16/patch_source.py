from pathlib import Path
root = Path('/root/sheng/dsh-worktrees/EZHY-002-memory14')

def replace(rel, old, new, count=1):
    p = root / rel
    s = p.read_text()
    assert s.count(old) == count, (rel, old, s.count(old))
    p.write_text(s.replace(old, new))
    print('patched', rel, 'count', count)

replace('drivers/DarwinBoot/DarwinBootPkg/Driver/WindowSize.h',
        'size <= 0x240000000ULL', 'size <= 0x400000000ULL')
replace('scripts/unixnu/devicetree.py',
        'if not 0x10000000 <= size <= 0x240000000 or size % 0x200000:',
        'if not 0x10000000 <= size <= 0x400000000 or size % 0x200000:')
replace('scripts/unixnu/devicetree.py',
        "raise Error('Owned memory must be 256 MiB to 9 GiB in 2 MiB steps')",
        "raise Error('Owned memory must be 256 MiB to 16 GiB in 2 MiB steps')")
replace('patches/xnu-12377/native-4k-bootstrap-capacity.patch',
        '/* Native 4 KiB: two roots plus up to ten L2 pages per mapping, for 9 GiB.',
        '/* Native 4 KiB: two roots plus up to twenty-four L2 pages per mapping, for 16 GiB.')
replace('patches/xnu-12377/native-4k-bootstrap-capacity.patch',
        '#define BOOTSTRAP_TABLE_SIZE (ARM_PGBYTES * 22)',
        '#define BOOTSTRAP_TABLE_SIZE (ARM_PGBYTES * 48)')
replace('drivers/DarwinBoot/Test/window-size.c',
        'const unsigned long long yes[]={0x10000000ULL,0xe0000000ULL,0x100000000ULL,0x130000000ULL,0x200000000ULL,0x240000000ULL};',
        'const unsigned long long yes[]={0x10000000ULL,0xe0000000ULL,0x100000000ULL,0x130000000ULL,0x200000000ULL,0x240000000ULL,0x380000000ULL,0x3c0000000ULL,0x400000000ULL};')
replace('drivers/DarwinBoot/Test/window-size.c',
        'const unsigned long long no[]={0,0xfffffffULL,0x10000001ULL,0x130001000ULL,0x240200000ULL,~0ULL};',
        'const unsigned long long no[]={0,0xfffffffULL,0x10000001ULL,0x130001000ULL,0x400200000ULL,~0ULL};')
replace('drivers/DarwinBoot/Test/make-fixtures.py',
        "'large-memory-window': [('darwinboot-memory-size', struct.pack('<Q', 0x240200000))],",
        "'large-memory-window': [('darwinboot-memory-size', struct.pack('<Q', 0x400200000))],")
