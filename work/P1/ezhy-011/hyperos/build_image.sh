#!/usr/bin/env bash
set -eu
base=$(readlink -f "/root/sheng/shared/work/P1/ezhy-011/hyperos")
python3 "$base/build_bootimg.py" \
  --stock /mnt/c/SGL/kshimc-build/os4-stock-boot.img \
  --shim "$base/BootShim.Dualboot.bin" \
  --fd "$(dirname "$base")/dsh-nosb/SILICIUM_UEFI.fd" \
  --rd "$base/UNXNFAT1.rd" \
  --out "$base/ezhy-011-dualboot-offline.img"
python3 - "$base/ezhy-011-dualboot-offline.img" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve().parent))
import patch_dualboot as pd
info=pd.inspect_boot_bytes(Path(sys.argv[1]).read_bytes())
print(info)
PY
