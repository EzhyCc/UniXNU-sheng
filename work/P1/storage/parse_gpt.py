from pathlib import Path
import struct, uuid, json, sys
base = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\backup-candidates\pad6spro-downgrade\gpt\images')
out = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\storage')
out.mkdir(parents=True, exist_ok=True)
report = {}
for lun in range(6):
    p = base / f'gpt_main{lun}.bin'
    b = p.read_bytes()
    sector = 4096
    off = sector  # header at LBA1
    if b[off:off+8] != b'EFI PART':
        # some images may use 512-byte sector; try
        sector = 512; off = sector
    if b[off:off+8] != b'EFI PART':
        report[f'lun{lun}']={'error':'no GPT header'}
        continue
    hdr = struct.unpack_from('<8sIIIIQQQQ16sQIII', b, off)
    entries_lba, count, esz = hdr[10], hdr[11], hdr[12]
    parts = []
    for i in range(count):
        eoff = entries_lba * sector + i * esz
        e = b[eoff:eoff+esz]
        if len(e) < 56 or e[:16] == b'\0'*16:
            continue
        first, last = struct.unpack_from('<QQ', e, 32)
        attrs = struct.unpack_from('<Q', e, 48)[0]
        name = e[56:128].decode('utf-16le', 'ignore').split('\0')[0]
        parts.append({'index': i, 'name': name, 'first_lba': first, 'last_lba': last,
                      'size_lba': last-first+1, 'size_bytes_sector4096': (last-first+1)*4096,
                      'type_guid': str(uuid.UUID(bytes_le=e[:16])), 'attrs': attrs})
    parts_sorted = sorted(parts, key=lambda x: x['first_lba'])
    gaps = []
    prev = None
    for x in parts_sorted:
        if prev is not None and x['first_lba'] > prev:
            gaps.append((prev, x['first_lba']-1, (x['first_lba']-prev)*sector))
        prev = max(prev or 0, x['last_lba'])
    report[f'lun{lun}']={'file': str(p), 'bytes': len(b), 'sector_size': sector, 'count': count, 'parts': parts,
                        'sorted': parts_sorted, 'gaps': gaps}
# dump a readable summary
lines=[]
for lun in range(6):
    r=report.get(f'lun{lun}',{})
    lines.append(f'=== LUN{lun} {r}')
    if 'parts' not in r:
        continue
    for x in r['sorted']:
        lines.append(f"{x['name']:32s} LBA {x['first_lba']:10d}..{x['last_lba']:10d} size {x['size_lba']:10d} sectors ({x['size_bytes_sector4096']/2**30:.3f} GiB)")
    lines.append('gaps:')
    for g in r['gaps']:
        lines.append(f'  {g[0]}..{g[1]} = {g[2]} sectors ({g[2]*4096/2**30:.3f} GiB)')
(out/'gpt-summary.txt').write_text('\n'.join(lines), encoding='utf-8')
(out/'gpt-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('\n'.join(lines[:120]))
