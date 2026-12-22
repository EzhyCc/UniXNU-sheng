#!/usr/bin/env bash
# Rebuild bf25-native-os4/NativeSelector.bin from its assembly source.
# Tested with: clang --target=aarch64-linux-gnu + llvm-objcopy.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$ROOT/bf25-native-os4"

python3 "$OUT/make-selector.py" "$OUT"
clang --target=aarch64-linux-gnu -c "$OUT/NativeSelector.S" -o "$OUT/NativeSelector.o"
llvm-objcopy -O binary "$OUT/NativeSelector.o" "$OUT/NativeSelector.bin"
rm -f "$OUT/NativeSelector.o"
sha256sum "$OUT/NativeSelector.bin"
