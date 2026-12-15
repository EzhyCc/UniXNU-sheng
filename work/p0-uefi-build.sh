#!/bin/bash
set -eu
U=/root/sheng/p0-work/uefi
T=/root/sheng/UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos
E=/root/sheng/UniXNU/out/feeds/mu_basecore-8f10084c
export WORKSPACE="$U" EDK_TOOLS_PATH="$E/BaseTools" CONF_PATH="$T/edk2-conf" PYTHON_COMMAND=python3
export PACKAGES_PATH="$U:$U/Platforms/Xiaomi:/root/sheng/p0-work/package:$T/tree/drivers/DarwinBoot:$E:$U/Common/Mu:$U/Common/Mu_OEM_Sample:$U/Silicon/Qualcomm:$U/Silicon/Silicium:$U/Silicium-ACPI:$U/Silicium-ACPI/Platforms/Xiaomi:$U/Silicium-ACPI/Silicon/Qualcomm"
export CLANG_BIN="$T/toolchain/"
export PATH="$E/BaseTools/BinWrappers/PosixLike:$E/BaseTools/Source/C/bin:$PATH"
export SOURCE_DATE_EPOCH=$(git -C "$U" log -1 --format=%ct)
git -C "$E" apply --check "$U/Resources/MuPatches/Gic-Spurious.patch"
git -C "$E" apply "$U/Resources/MuPatches/Gic-Spurious.patch"
trap 'git -C "$E" apply --reverse "$U/Resources/MuPatches/Gic-Spurious.patch"' EXIT
cd "$U"
build -p Platforms/Xiaomi/shengPkg/sheng.dsc -a AARCH64 -b DEBUG -t CLANGPDB -n 8 -D FD_BASE=0xa7100000 -D FD_SIZE=0x300000 -D FD_BLOCKS=768 -D ENABLE_SECUREBOOT=1 -D DEVICE_MODEL=sheng -D MEMORY_PROTECTION=TRUE -D SHIP_MODE=FALSE -D BUILDID_STRING=sheng-research -D SHENG_BOOT_GUARD=1 > /root/sheng/p0-work/firmware-diag.log 2>&1
sha256sum "$U/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd"
