#!/bin/bash
set -eu
D=$(cd "$(dirname "$0")" && pwd)
cd /root/sheng/device-hm
L=$(mktemp -d /tmp/sheng-check.XXXXXX)
cp -r package scripts hal "$L/"
mkdir "$L/bin" "$L/kits" "$L/drivers"
ln -s ../package "$L/kits/sheng"
ln -s "$PWD/drivers/ShengNovatekTouch" "$L/drivers/"
ln -s /root/sheng/UniXNU/drivers/QcomGeniSpi "$L/drivers/"
ln -s /usr/bin/clang "$L/bin/cc"
ln -s /usr/bin/clang++ "$L/bin/c++"
ln -s "$PWD/drivers/Ath12kWifi" "$L/drivers/"
cd "$L"
patch -p0 < "$D/host-only.diff"
export PATH="$L/bin:$PATH"
out=$(mktemp -d "$D/recheck.XXXXXX")
echo "$out"
failed=0
while read -r n rc; do
  if timeout 45 python3 "scripts/$n.py" > "$out/$n.log" 2>&1; then echo "$n PASS"; else echo "$n FAIL"; failed=1; fi
done < "$D/results.txt" > "$out/status.txt"
cat "$out/status.txt"
exit "$failed"