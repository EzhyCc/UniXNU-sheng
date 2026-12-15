from pathlib import Path
import hashlib
import zlib

root = Path(__file__).resolve().parent
for rel in ("images/boot.img",):
    p = root / rel
    data = p.read_bytes()
    print(rel)
    print("bytes", len(data))
    print("sha256", hashlib.sha256(data).hexdigest())
    print("crc32", f"{zlib.crc32(data) & 0xffffffff:08x}")
