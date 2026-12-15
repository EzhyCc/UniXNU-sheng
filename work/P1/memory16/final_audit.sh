#!/usr/bin/env bash
set -e
wt=/root/sheng/dsh-worktrees/EZHY-002-memory14
cand=/root/sheng/shared/work/P1/memory16/candidate14
echo '--- source patch reverse check'
git -C "$wt" apply --reverse --check "$cand/source-changes.patch"
echo '--- board patch forward check (not applied)'
git -C /root/sheng/device-hm apply --check "$cand/board-memory14.patch"
echo '--- window host test'
clang -std=c11 -Wall -Wextra -Werror "$wt/drivers/DarwinBoot/Test/window-size.c" -o /tmp/window-size-test
/tmp/window-size-test
echo '--- generator test'
cd "$wt" && python3 /root/sheng/shared/work/P1/memory16/test_generator.py
echo '--- candidate verification'
python3 /root/sheng/shared/work/P1/memory16/verify14.py > /tmp/final-verify.json
tail -3 /tmp/final-verify.json
echo '--- shared default fd'
sha256sum /root/sheng/uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd
echo '--- manifest parse'
python3 - <<'PY'
import json
p='/root/sheng/shared/work/P1/memory16/candidate14/manifest.json'
d=json.load(open(p))
assert d['candidate']=='EZHY-002-MEM14-OFFLINE-01'
print('manifest ok:',d['status'],d['hardware_verified'])
PY
