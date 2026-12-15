#!/usr/bin/env bash
ls -ld /root/sheng/dsh-worktrees/EZHY-002-uefi-high/Platforms/Xiaomi/shengPkg/Include
ls -l /root/sheng/dsh-worktrees/EZHY-002-uefi-high/Platforms/Xiaomi/shengPkg/Include/BootResetCore.h 2>&1 || true
ls -l /root/sheng/uefi-sheng/Platforms/Xiaomi/shengPkg/Include/BootResetCore.h
id
findmnt -no SOURCE,FSTYPE,OPTIONS /
ps aux | grep -E 'wsl|cmd.exe' | grep -v grep | head -10 || true
