from pathlib import Path
import struct, hashlib, json
p = Path('/root/sheng/shared/work/P1/memory16/candidate14/kernel.macho')
b = p.read_bytes()

def symbols(base):
    off = base + 32
    for _ in range(struct.unpack_from('<I', b, base + 16)[0]):
        cmd, size = struct.unpack_from('<II', b, off)
        if cmd == 2:
            so, n, st, sz = struct.unpack_from('<4I', b, off + 8)
            found = {}
            for i in range(n):
                ix, t, se, d, v = struct.unpack_from('<IBBHQ', b, so + 16*i)
                name = b[st+ix:b.find(b'\0', st+ix)].decode(errors='replace')
                if name in ('_bootstrap_pagetables', '_avail_end'): found[name] = v
            return found
        off += size
    return {}

s = symbols(0)
off = 32
entries = []
for _ in range(struct.unpack_from('<I', b, 16)[0]):
    cmd, size = struct.unpack_from('<II', b, off)
    if cmd == 0x80000035:
        pos, si = struct.unpack_from('<QI', b, off + 16)
        name = b[off+si:off+size].split(b'\0')[0].decode()
        entries.append(name)
        if name == 'com.apple.kernel' and not s: s = symbols(pos)
    off += size
result = dict(bytes=len(b), sha256=hashlib.sha256(b).hexdigest(), entries=len(entries), symbols={k:hex(v) for k,v in s.items()})
assert len(s) == 2
result['table_bytes'] = s['_avail_end'] - s['_bootstrap_pagetables']
result['pages'] = result['table_bytes'] // 4096
assert result['pages'] == 48, result
assert result['entries'] == 80, result
print(json.dumps(result, indent=2))
Path('/root/sheng/shared/work/P1/memory16/candidate14/kernel-check.json').write_text(json.dumps(result, indent=2)+'\n')
