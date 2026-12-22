#!/usr/bin/env bash
set -eu
base=$(readlink -f "/root/sheng/shared/work/P1/ezhy-011/hyperos")
edk=/root/sheng/ezhy-010/UniXNU/out/feeds/mu_basecore-8f10084c
tc=/root/sheng/ezhy-010/UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/toolchain
tmp=$(mktemp -d /tmp/hyperos-reset.XXXXXX)
cd "$tmp"
"$tc/clang" --target=aarch64-unknown-windows-msvc -ffreestanding -fno-stack-protector \
  -mno-stack-arg-probe -fshort-wchar -fno-builtin -mno-red-zone -Os \
  -I"$edk/MdePkg/Include" -I"$edk/MdePkg/Include/AArch64" \
  -c "$base/HyperOsReset.c" -o HyperOsReset.obj
"$tc/lld-link" -subsystem:efi_application -entry:efi_main -nodefaultlib \
  -out:"$base/HyperOsReset.efi" HyperOsReset.obj
ls -l "$base/HyperOsReset.efi"
