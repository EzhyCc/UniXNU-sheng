from pathlib import Path
import struct, uuid, json
base = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\backup-candidates\pad6spro-downgrade\gpt\images')
out = Path(r'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\storage')
userdata_bytes = 0xF2DABBB000
lines=[]
for lun in range(6):
    b=(base/f'gpt_main{lun}.bin').read_bytes()
    sector=4096 if b[4096:4104]==b'EFI PART' else 512
    off=sector
    if b[off:off+8]!=b'EFI PART':
        lines.append(f'LUN{lun}: no GPT header')
        continue
    hdr=struct.unpack_from('<8sIIIIQQQQ16sQIII',b,off)
    first_usable,last_usable=hdr[7],hdr[8]
    backup=hdr[6]; entries_lba=hdr[10]; count=hdr[11]
    parts=[]
    for i in range(count):
        e=b[entries_lba*sector+i*128:entries_lba*sector+(i+1)*128]
        if len(e)<128 or e[:16]==b'\0'*16: continue
        first,last=struct.unpack_from('<QQ',e,32)
        name=e[56:128].decode('utf-16le','ignore').split('\0')[0]
        parts.append((name,first,last))
    lines.append(f'LUN{lun}: sector={sector} count={count} first_usable={first_usable} last_usable={last_usable} backup_lba={backup}')
    for name,first,last in parts:
        if name in ('userdata','super','meta','boot_a','vendor_boot_a','recovery_a','vbmeta_system_a') or len(parts)<=8:
            lines.append(f'  {name:24s} {first}..{last}  {(last-first+1)*sector/2**30:.3f} GiB')
    if lun==0:
        starts=[x for x in parts if x[0]=='userdata']
        if starts:
            first=starts[0][1]
            sectors=(userdata_bytes+sector-1)//sector
            calc_last=first+sectors-1
            lines.append(f'  userdata first={first}, fastboot_size={userdata_bytes} B = {sectors} sectors, calc_last={calc_last}')
            lines.append(f'  header last_usable={last_usable}; calc_last minus last_usable={calc_last-last_usable}')
            lines.append(f'  GPT last-usable partition space = {last_usable-first+1} sectors (if userdata end aligns)')
                 
# candidate splits: macos 512 GB decimal = 512_000_000_000 bytes; 512 GiB = 512*2^30
for label,size in [('512GB_decimal',512_000_000_000),('512GiB',512*2**30)]:
    sectors=(size+4095)//4096
    the_end=3_094_592 + ((userdata_bytes+4095)//4096) - 1
    macos_first=the_end - sectors + 1
    lines.append(f'{label}: {sectors} sectors; from current userdata end ({the_end}) -> macos {macos_first}..{the_end}, remaining userdata {3_094_592}..{macos_first-1}, remaining {(macos_first-3_094_592)*4096/2**30:.3f} GiB')
(out/'gpt-concise.txt').write_text('\n'.join(lines),encoding='utf-8')
print('\n'.join(lines))
