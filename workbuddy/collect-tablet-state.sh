#!/bin/zsh
# Read-only tablet state collection for WorkBuddy on macOS.
set -u
OUT="${1:-$HOME/Desktop/workbuddy-state-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT"
run() {
  name="$1"; shift
  # shellcheck disable=SC2068
  "$@" > "$OUT/$name.txt" 2> "$OUT/$name.err" || true
}

run sw_vers sw_vers
run uname uname -a
run hw_memsize sysctl -n hw.memsize
run hw_ncpu sysctl -n hw.ncpu
run pmset_batt pmset -g batt
run df_h df -h
run diskutil diskutil list
run displays system_profiler SPDisplaysDataType
run ioreg_gpu ioreg -r -c AGXAccelerator -l
run gpu_bundles_find find /Library/GPUBundles -maxdepth 3 -type f 2>/dev/null
run windowserver_ps ps -axo pid,pcpu,pmem,etime,comm

# A bounded recent WindowServer/GPU log sample.
log show --last 5m --style compact   --predicate 'process == "WindowServer" OR eventMessage CONTAINS[c] "NativeAdreno" OR eventMessage CONTAINS[c] "AGX"'   2>/dev/null | tail -300 > "$OUT/windowserver-log.txt" || true

# Record the exact collection time and host identity.
date '+%Y-%m-%d %H:%M:%S %z' > "$OUT/collected-at.txt"
hostname > "$OUT/hostname.txt"
echo "$OUT"
