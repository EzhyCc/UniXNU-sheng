#!/usr/bin/env bash
set -eu
base=$(readlink -f "/root/sheng/shared/work/P1/ezhy-011/hyperos")
tmp=$(mktemp -d /tmp/hyperos-shim.XXXXXX)
cd "$tmp"
clang --target=aarch64-linux-gnu -c "$base/BootShim.Dualboot.S" -o BootShim.Dualboot.o \
  -DFD_BASE=0xA7100000 -DFD_SIZE=0x00300000
llvm-objcopy -O binary BootShim.Dualboot.o "$base/BootShim.Dualboot.bin"
python3 - "$base/BootShim.Dualboot.bin" <<'PY'
import struct,sys
b=open(sys.argv[1],'rb').read()
print('shim len',len(b))
print('code0 0x%08x code1 0x%08x text 0x%x image 0x%x flags 0x%x' % (
  struct.unpack_from('<I',b,0)[0],struct.unpack_from('<I',b,4)[0],
  struct.unpack_from('<Q',b,8)[0],struct.unpack_from('<Q',b,16)[0],struct.unpack_from('<Q',b,24)[0]))
print('fd_base 0x%x fd_size 0x%x ksize 0x%x' % struct.unpack_from('<QQQ',b,0x20))
print('magic38',b[0x38:0x3c],'sig40',b[0x40:0x48],'ext60',b[0x60:0x68])
PY
