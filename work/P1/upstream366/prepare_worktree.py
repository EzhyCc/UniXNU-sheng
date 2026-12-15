#!/usr/bin/env python3
"""Apply the upstream PR #366 strip-debug increment to an isolated UniXNU worktree.

This does not commit, merge, or touch the active UniXNU checkout.
"""
from pathlib import Path
import shutil
import sys

root = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    raise SystemExit(f"usage: {sys.argv[0]} WORKTREE")
worktree = Path(sys.argv[1]).resolve()
profile = worktree / "profiles/os/macos-27.3-26C5035r"
patch = profile / "patches/xnu-12377/macos-perf-strip-dev-overhead.patch"
series = profile / "patches/xnu/series"
config = profile / "configs/macos.config"
build = worktree / "scripts/build-xnu-4k-baseline.sh"

if not profile.is_dir():
    raise SystemExit(f"profile not found under {worktree}")

shutil.copyfile(root / "macos-perf-strip-dev-overhead.patch", patch)

text = series.read_text()
anchor = "../xnu-12377/macos-disable-ios-cs-enforcement.patch\n"
entry = "../xnu-12377/macos-perf-strip-dev-overhead.patch\n"
if entry not in text:
    if text.count(anchor) != 1:
        raise SystemExit("series anchor count is not one")
    text = text.replace(anchor, anchor + entry, 1)
    series.write_text(text)

text = config.read_text()
line = 'CONFIG_XNU_UBSAN_MINIMAL_RUNTIME="DEBUG"\n'
if line not in text:
    if not text.endswith("\n"):
        text += "\n"
    config.write_text(text + line)

text = build.read_text()
old = '  BUILD_LTO=0 BOUND_CHECKS=0 BUILD_WERROR="${XNU_BUILD_WERROR:-0}" MAKEJOBS=-j"${JOBS:-4}" \\\n'
new = '  BUILD_LTO=0 BOUND_CHECKS=0 ${XNU_UBSAN_MINIMAL_RUNTIME:+UBSAN_MINIMAL_RUNTIME="$XNU_UBSAN_MINIMAL_RUNTIME"} BUILD_WERROR="${XNU_BUILD_WERROR:-0}" MAKEJOBS=-j"${JOBS:-4}" \\\n'
if new not in text:
    if text.count(old) != 1:
        raise SystemExit("build-script line count is not one")
    build.write_text(text.replace(old, new, 1))

print("applied PR #366 strip-debug increment to", worktree)
