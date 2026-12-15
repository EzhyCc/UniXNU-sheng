from pathlib import Path
import sys, json, hashlib, hmac, tomllib, subprocess as sp, struct, zlib
root = Path('/root/sheng/shared/work/P1/memory16/candidate14')
sys.path.insert(0, '/root/sheng/UniXNU/scripts')
from unixnu import vendor_boot, ramdisk, boot_template
sha = lambda b: hashlib.sha256(b).hexdigest()
# vendor_boot chain
vb = root/'vendor_boot-14G-39612E4C.img'
b = vb.read_bytes(); v = vendor_boot.parse(b)
assert len(b) == 100663296
assert v['ramdisk'] == (root/'new.rd').read_bytes()
ramdisk.decode(root/'new.rd', root/'verified.fat')
fat = root/'verified.fat'
assert fat.read_bytes() == (root/'new.fat').read_bytes()
read = lambda n: sp.check_output(['mcopy','-i',str(fat),'::/EFI/UniXNU/'+n,'-'])
cfg = tomllib.loads(read('unixnu.toml').decode())
assert cfg['entry'][0]['title'] == '14G Window K-39612E4C'
assert cfg['boot']['timeout'] == 3 and cfg['boot']['default'] == 'xnu'
assert 'data-reset' not in cfg['entry'][0]['args']
k = read('Payloads/kernel.macho'); j = json.loads(read('Payloads/kernel.macho.crypto-hmac.json'))
assert sha(k) == j['kernel_sha256'] == 'd2de0593f37be7922ebeed0e1db388e9d00612213ed4d1ee2b4fa4f4f0f1a8b6'
i = int(j['code_file_offset'], 16); h = int(j['hmac_file_offset'], 16)
assert hmac.digest(bytes(1), k[i:i+j['code_bytes']], 'sha256') == k[h:h+32]
# kernel parsed independently from extracted bytes
def boot_pages(buf):
    assert buf[:4] == b'\xcf\xfa\xed\xfe'
    def symbols(base):
        off = base + 32
        for _ in range(struct.unpack_from('<I', buf, base + 16)[0]):
            cmd, size = struct.unpack_from('<II', buf, off)
            if cmd == 2:
                so, n, st, sz = struct.unpack_from('<4I', buf, off + 8)
                found = {}
                for q in range(n):
                    ix, t, se, d, val = struct.unpack_from('<IBBHQ', buf, so + 16*q)
                    name = buf[st+ix:buf.find(b'\0', st+ix)].decode(errors='replace')
                    if name in ('_bootstrap_pagetables','_avail_end'): found[name] = val
                return found
            off += size
        return {}
    s = symbols(0)
    off = 32
    names = []
    for _ in range(struct.unpack_from('<I', buf, 16)[0]):
        cmd, size = struct.unpack_from('<II', buf, off)
        if cmd == 0x80000035:
            pos, si = struct.unpack_from('<QI', buf, off + 16)
            nm = buf[off+si:off+size].split(b'\0')[0].decode()
            names.append(nm)
            if nm == 'com.apple.kernel' and not s: s = symbols(pos)
        off += size
    assert len(s) == 2
    return (s['_avail_end'] - s['_bootstrap_pagetables']) // 4096, len(names)
pages, entries = boot_pages(k)
assert pages == 48 and entries == 80
# candidate ADT
adt = read('Payloads/kernel.macho.adt')
assert struct.pack('<Q', 0x380000000) in adt and struct.pack('<Q', 0x880000000) in adt
assert b'Qualcomm Snapdragon 8 Gen 2\0' in adt
# boot loader v4
boot = (root/'boot-loader-v4.img').read_bytes()
assert boot[:8] == b'ANDROID!' and struct.unpack_from('<I', boot, 40)[0] == 4
ks, rs, osv, hs = struct.unpack_from('<4I', boot, 8)
assert rs == 0 and len(boot) == 4096 + ((ks + 4095)//4096)*4096
kernel_blob = boot[4096:4096+ks]
d = zlib.decompressobj(31)
combined = d.decompress(kernel_blob, 64<<20)
assert d.eof and len(combined) < (64<<20)
fv = combined.find(b'_FVH', 192)
assert fv > 40
firmware = combined[fv-40:]
assert firmware == (root/'SILICIUM_UEFI.fd').read_bytes()
loader_guid = '1b64af87-8415-4b57-9b16-680d70913b9f'
pe = boot_template.loader_pe(firmware, loader_guid)
assert pe == (root/'DarwinBoot.candidate.efi').read_bytes()
tree = d.unused_data
assert tree[:4] == b'\xd0\x0d\xfe\xed' and struct.unpack_from('>I', tree, 4)[0] == len(tree)
# independent v4 kernel equals the v0 kernel
v0 = (root/'boot-loader-v0.img').read_bytes()
vk = struct.unpack_from('<I', v0, 8)[0]
assert v0[4096:4096+vk] == kernel_blob
report = dict(vendor_boot_bytes=len(b), vendor_boot_sha256=sha(b), kernel_sha256=sha(k), kernel_pages=pages,
              fileset_entries=entries, kernel_hmac='pass', adt_sha256=sha(adt), adt_memory_size='0x380000000',
              adt_memory_floor='0x880000000', menu_title=cfg['entry'][0]['title'], kernel_args=cfg['entry'][0]['args'],
              boot_loader_bytes=len(boot), boot_loader_sha256=sha(boot), boot_header_version=4,
              boot_ramdisk_bytes=rs, embedded_fd_sha256=sha(firmware), embedded_loader_sha256=sha(pe),
              dtb_bytes=len(tree), dtb_sha256=sha(tree), hardware_verified=False)
(root/'verification.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
