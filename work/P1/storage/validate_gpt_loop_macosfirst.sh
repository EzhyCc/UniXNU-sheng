#!/bin/bash
set -e
cd /root/sheng/shared/work/P1/storage
python3 - <<'PY'
from pathlib import Path
import json
base = Path('/root/sheng/shared/work/P1/storage/gpt-candidate-512giB-macosfirst')
d = json.loads((base / 'layout.json').read_text())
last = d['geometry']['last_usable_lba']
total = (last + 6) * 4096
img = Path('/root/sheng/gpt-candidate-macosfirst-validate.img')
with img.open('wb') as f:
    f.truncate(total)
    f.seek(0)
    f.write((base / 'gpt_main0.bin').read_bytes())
    f.seek((last + 1) * 4096)
    f.write((base / 'gpt_backup0.bin').read_bytes())
print('sparse image', img, 'bytes', total, 'allocated blocks', img.stat().st_blocks)
PY
LOOP=$(losetup -f --show --sector-size 4096 /root/sheng/gpt-candidate-macosfirst-validate.img)
echo "loop=$LOOP"
sgdisk -p "$LOOP" > /root/sheng/shared/work/P1/storage/gpt-candidate-512giB-macosfirst/sgdisk-validation.txt
sgdisk -v "$LOOP" >> /root/sheng/shared/work/P1/storage/gpt-candidate-512giB-macosfirst/sgdisk-validation.txt 2>&1 || true
tail -80 /root/sheng/shared/work/P1/storage/gpt-candidate-512giB-macosfirst/sgdisk-validation.txt
losetup -d "$LOOP"
rm -f /root/sheng/gpt-candidate-macosfirst-validate.img
