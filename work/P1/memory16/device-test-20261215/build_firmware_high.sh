#!/usr/bin/env bash
set -euo pipefail
uefi=/root/sheng/dsh-worktrees/EZHY-002-uefi-high
edk2=/root/sheng/UniXNU/out/feeds/mu_basecore-8f10084c
memwt=/root/sheng/dsh-worktrees/EZHY-002-memory14
cand=/root/sheng/shared/work/P1/memory16/candidate14-high
mkdir -p "$cand"
fd="$uefi/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd"
export WORKSPACE="$uefi"
export EDK_TOOLS_PATH="$edk2/BaseTools"
export CONF_PATH=/root/sheng/UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/edk2-conf
export PACKAGES_PATH="$uefi:$uefi/Platforms/Xiaomi:$memwt/package:$memwt/drivers/DarwinBoot:$edk2:$uefi/Common/Mu:$uefi/Common/Mu_OEM_Sample:$uefi/Silicon/Qualcomm:$uefi/Silicon/Silicium:$uefi/Silicium-ACPI:$uefi/Silicium-ACPI/Platforms/Xiaomi:$uefi/Silicium-ACPI/Silicon/Qualcomm"
export PYTHON_COMMAND=python3
export CLANG_BIN=/usr/bin/
export PATH="$EDK_TOOLS_PATH/BinWrappers/PosixLike:$EDK_TOOLS_PATH/Source/C/bin:$PATH"
export SOURCE_DATE_EPOCH="$(git -C "$uefi" log -1 --format=%ct)"
cd "$uefi"
build -p Platforms/Xiaomi/shengPkg/sheng.dsc -a AARCH64 -b DEBUG -t CLANGPDB -n "$(nproc)" \
  -D FD_BASE=0xa7100000 -D FD_SIZE=0x300000 -D FD_BLOCKS=768 \
  -D ENABLE_SECUREBOOT=1 -D DEVICE_MODEL=sheng -D MEMORY_PROTECTION=TRUE -D SHIP_MODE=FALSE \
  -D BUILDID_STRING=sheng-research -D SHENG_BOOT_GUARD=1 \
  > "$cand/firmware-build.log" 2>&1
cp -a "$fd" "$cand/SILICIUM_UEFI.fd"
sha256sum "$cand/SILICIUM_UEFI.fd"
ls -l "$cand/SILICIUM_UEFI.fd"
tail -20 "$cand/firmware-build.log"
