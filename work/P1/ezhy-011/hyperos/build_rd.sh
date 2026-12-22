#!/usr/bin/env bash
set -eu
base=$(readlink -f "/root/sheng/shared/work/P1/ezhy-011/hyperos")
cd /root/sheng/ezhy-010
tmp=$(mktemp -d /tmp/hyperos-rd.XXXXXX)
python3 - "$base" "$tmp" <<'PY'
import zlib,struct,sys
from pathlib import Path
base=Path(sys.argv[1]); tmp=Path(sys.argv[2])
img=(base.parent/'dsh-nosb'/'ezhy-011-8315fb25311d-offline.img').read_bytes()
ksz=struct.unpack_from('<I',img,8)[0]
d=zlib.decompressobj(31); raw=d.decompress(img[4096:4096+ksz]); assert d.eof
assert raw[3146064:3146072]==b'UNXNFAT1', raw[3146064:3146072]
(tmp/'old.rd').write_bytes(raw[3146064:])
print('old rd',len(raw)-3146064)
PY
python3 - "$tmp" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,'UniXNU/scripts')
from unixnu import ramdisk
t=Path(sys.argv[1])
tools=['uefi-sheng','UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/tree']
ramdisk.decode(t/'old.rd',t/'fat',*tools)
PY
mcopy -o -i "$tmp/fat" "$base/HyperOsReset.efi" ::/EFI/UniXNU/Payloads/android.efi
python3 - "$tmp" "$base" <<'PY'
import sys,hashlib
from pathlib import Path
sys.path.insert(0,'UniXNU/scripts')
from unixnu import ramdisk
t=Path(sys.argv[1]); base=Path(sys.argv[2])
tools=['uefi-sheng','UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/tree']
ramdisk.encode(t/'fat',t/'new.rd',*tools)
b=(t/'new.rd').read_bytes()
assert b[:8]==b'UNXNFAT1'
(base/'UNXNFAT1.rd').write_bytes(b)
print('new rd',len(b),hashlib.sha256(b).hexdigest())
PY
