from pathlib import Path
import struct
base = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\backup-candidates\pad6spro-downgrade\gpt\images')
for n in ['gpt_main0.bin', 'gpt_both0.bin', 'gpt_backup0.bin']:
    p = base / n
    b = p.read_bytes()
    print('\n', n, len(b))
    for off in range(0, len(b), 4096):
        if b[off:off + 8] == b'EFI PART':
            hdr = struct.unpack_from('<8sIIIIQQQQ16sQIII', b, off)
            cur, bak, first, last = hdr[5], hdr[6], hdr[7], hdr[8]
            count, esz, elba = hdr[11], hdr[12], hdr[10]
            print(' header@', off, 'cur', cur, 'backup', bak, 'usable', first, last, 'elba', elba, 'count', count, 'esz', esz)
