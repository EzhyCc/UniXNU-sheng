from pathlib import Path
import sys, json, hashlib, zlib, struct, uuid
sys.path.insert(0, '/root/sheng/dsh-worktrees/EZHY-002-memory14/scripts')
from unixnu import boot_template
sha = lambda b: hashlib.sha256(b).hexdigest()
old = Path('/root/sheng/shared/work/P1/memory16/candidate14')
new = Path('/root/sheng/shared/work/P1/memory16/candidate14-high')
oldfd = (old/'SILICIUM_UEFI.fd').read_bytes()
newfd = (new/'SILICIUM_UEFI.fd').read_bytes()

def modules(fd):
    expanded = boot_template.compressed_volume(fd)[4]
    _, _, files = boot_template.fv_files(expanded, 8)
    return {guid: file for _, guid, file in files}

a, b = modules(oldfd), modules(newfd)
assert set(a) == set(b) and len(a) == 56
xref = Path('/root/sheng/dsh-worktrees/EZHY-002-uefi-high/Build/shengPkg/DEBUG_CLANGPDB/FV/Guid.xref').read_text().lower()
names = {}
for line in xref.splitlines():
    f = line.split()
    if len(f) >= 2:
        names[f[0].lower()] = f[1]
changed = [g for g in a if a[g] != b[g]]
print('changed modules:', [(g, names.get(g)) for g in changed])
# Boot image contains the new FD and the same DTB as the previous candidate.
boot = (new/'boot-loader-v4.img').read_bytes()
assert boot[:8] == b'ANDROID!' and struct.unpack_from('<I', boot, 40)[0] == 4
ks, rs, osv, hs = struct.unpack_from('<4I', boot, 8)
assert rs == 0 and len(boot) == 4096 + ((ks + 4095)//4096)*4096
d = zlib.decompressobj(31)
combined = d.decompress(boot[4096:4096+ks], 64<<20)
assert d.eof
fv = combined.find(b'_FVH', 192)
embedded = combined[fv-40:]
assert embedded == newfd
loader = boot_template.loader_pe(embedded, '1b64af87-8415-4b57-9b16-680d70913b9f')
oldboot = (old/'boot-loader-v4.img').read_bytes()
od = zlib.decompressobj(31); oc = od.decompress(oldboot[4096:4096+struct.unpack_from('<I', oldboot, 8)[0]], 64<<20)
ofv = oc.find(b'_FVH', 192)
assert od.unused_data == d.unused_data, 'DTB differs from candidate 1'
oldloader = boot_template.loader_pe(oldfd, '1b64af87-8415-4b57-9b16-680d70913b9f')

def text_section(data):
    assert data[:2] == b'MZ'
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    n = struct.unpack_from('<H', data, pe + 6)[0]
    opt = struct.unpack_from('<H', data, pe + 20)[0]
    table = pe + 24 + opt
    for i in range(n):
        at = table + 40 * i
        name = data[at:at+8].split(b'\0', 1)[0]
        if name == b'.text':
            size = struct.unpack_from('<I', data, at + 16)[0]
            raw = struct.unpack_from('<I', data, at + 20)[0]
            return data[raw:raw+size]
    raise ValueError('no .text')
old_text = text_section(oldloader); new_text = text_section(loader)
assert old_text == new_text, 'DarwinBoot .text changed'
report = dict(old_fd_sha256=sha(oldfd), new_fd_sha256=sha(newfd),
              old_boot_sha256=sha(oldboot), new_boot_sha256=sha(boot),
              changed_modules=[{'guid': g, 'name': names.get(g)} for g in changed],
              darwinboot_text_unchanged=True, dtb_sha256=sha(d.unused_data),
              embedded_fd_sha256=sha(embedded), firmware_change='MemoryMapLib high-bank cap 0xb00000000 -> 0xc00000000')
(new/'verification.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
