#!/usr/bin/env bash
set -e
cd /root/sheng/shared/work/P1/memory16/candidate14
echo '--- hashes'
sha256sum SILICIUM_UEFI.fd boot-loader-v4.img vendor_boot-14G-39612E4C.img kernel.macho kernel.macho.adt source-changes.patch board-memory14.patch baseline-SILICIUM_UEFI-f9e43694.fd
echo '--- revs'
git -C /root/sheng/dsh-worktrees/EZHY-002-memory14 rev-parse HEAD
git -C /root/sheng/dsh-worktrees/EZHY-002-memory14 branch --show-current
git -C /root/sheng/dsh-worktrees/EZHY-002-memory14/drivers/DarwinBoot rev-parse HEAD 2>/dev/null || echo 'driver git file removed in worktree; source main submodule HEAD:'
git -C /root/sheng/UniXNU/drivers/DarwinBoot rev-parse HEAD
git -C /root/sheng/device-hm rev-parse HEAD
git -C /root/sheng/uefi-sheng rev-parse HEAD
clang --version | head -1
echo '--- tree branch status'
git -C /root/sheng/dsh-worktrees/EZHY-002-memory14 status --short | head -20
