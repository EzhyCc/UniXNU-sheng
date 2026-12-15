#!/usr/bin/env bash
set -euo pipefail
disk=$(df -BG /root/sheng | awk 'NR==2 {print $4}')
echo "free: $disk"
base=/root/sheng/dsh-worktrees/EZHY-002-memory14
if [ ! -d "$base" ]; then
  git -C /root/sheng/UniXNU worktree add -b dsh/EZHY-002-memory14 "$base" 77b6ba9f91412f4956ebbbb089c567cbd88dbff8
fi
if [ ! -f "$base/drivers/DarwinBoot/DarwinBootPkg/Driver/WindowSize.h" ]; then
  rm -rf "$base/drivers/DarwinBoot"
  cp -a /root/sheng/UniXNU/drivers/DarwinBoot "$base/drivers/DarwinBoot"
  rm -rf "$base/drivers/DarwinBoot/Test/__pycache__"
fi
echo "worktree: $base"
git -C "$base" status --short | head -20
test -f "$base/drivers/DarwinBoot/DarwinBootPkg/Driver/WindowSize.h"
