#!/usr/bin/env bash
set -e
echo '--- top components blocks'
grep -n '^\["components"\]' /root/sheng/device-hm/board.toml || true
grep -n -A4 '^\["components"\]' /root/sheng/device-hm/board.toml || true
echo '--- macos archives entry'
grep -n '^\["os_overrides"."macos-27.3-26C5035r"."kernel"\]' /root/sheng/device-hm/board.toml || true
echo '--- p0 and p1 touch strings'
wc -c /root/sheng/shared/work/P1/memory16/p0-07.kernel.macho /root/sheng/shared/work/P1/memory16/candidate14/kernel.macho
