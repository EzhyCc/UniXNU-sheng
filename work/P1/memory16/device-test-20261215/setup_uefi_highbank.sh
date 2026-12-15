#!/usr/bin/env bash
set -euo pipefail
base=/root/sheng/uefi-sheng
wt=/root/sheng/dsh-worktrees/EZHY-002-uefi-high
if [ ! -d "$wt" ]; then
  git -C "$base" worktree add -b dsh/EZHY-002-highbank "$wt" HEAD
fi
# Recreate the untracked-working-tree view of submodules with read-only symlinks
# to the already initialized checkouts in the base source tree.
while read -r key path; do
  target="$wt/$path"
  if [ -d "$target" ] && [ ! -L "$target" ]; then
    if [ -z "$(ls -A "$target")" ]; then
      rmdir "$target"
    fi
  fi
  mkdir -p "$(dirname "$target")"
  if [ ! -e "$target" ]; then
    ln -s "$base/$path" "$target"
    echo "link $path"
  fi
done < <(git -C "$base" config -f .gitmodules --get-regexp '^submodule\..*\.path$')
python3 - <<'PY'
from pathlib import Path
p=Path('/root/sheng/dsh-worktrees/EZHY-002-uefi-high/Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c')
s=p.read_text()
old='    UINT64 End = MIN (Free[I].End, 0xb00000000ULL) & ~0xfffULL;'
new='    UINT64 End = MIN (Free[I].End, 0xc00000000ULL) & ~0xfffULL;'
assert s.count(old)==1, s.count(old)
p.write_text(s.replace(old,new))
print('patched high-bank cap to 0xc00000000')
PY
git -C "$wt" diff -- Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c
