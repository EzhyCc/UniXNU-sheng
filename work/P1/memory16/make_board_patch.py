from pathlib import Path
import difflib
src = Path('/root/sheng/device-hm/board.toml')
s = src.read_text()
old = '"owned_memory_size" = "0x240000000"'
new = '"owned_memory_size" = "0x380000000"'
assert s.count(old) == 1
s = s.replace(old, new)
old = '"owned_memory_floor" = "0x8C0000000"'
new = '"owned_memory_floor" = "0x880000000"'
assert s.count(old) == 1
s = s.replace(old, new)
old = '"owned_memory_outside_reserved" = ["0xd0000000:0x10000", "0x880000000:0x280000000"]'
new = '"owned_memory_outside_reserved" = ["0xd0000000:0x10000", "0x800000000:0x300000000"]'
assert s.count(old) == 1
s = s.replace(old, new)
original = src.read_text().splitlines(True)
dest = Path('/root/sheng/shared/work/P1/memory16/candidate14/board-memory14.patch')
dest.write_text(''.join(difflib.unified_diff(original, s.splitlines(True), fromfile='a/board.toml', tofile='b/board.toml', n=3)))
print(dest)
