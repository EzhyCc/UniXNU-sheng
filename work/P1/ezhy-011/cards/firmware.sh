set -eu
cd /root/sheng
out=$(readlink -f shared/work/P1/ezhy-011/cards)
mkdir -p ezhy-011
tmp=$(mktemp -d /root/sheng/ezhy-011/run.XXXXXX)
mkdir "$tmp"/{upper,work,merged}
mount --make-rprivate /
mount -t overlay overlay -o lowerdir=/root/sheng/ezhy-010,upperdir=$tmp/upper,workdir=$tmp/work "$tmp/merged"
mount --bind "$tmp/merged" /root/sheng/ezhy-010
cd ezhy-010
python3 "$out/../patch.py"
python3 "$out/adapt.py"
git -C UniXNU diff -- package > "$out/menu.patch"
git -C uefi-sheng diff -- Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c > "$out/memory.patch"
cd UniXNU
export UNIXNU_TOOLCHAIN=/opt/unixnu-linux JOBS=12
./unixnu build firmware --os macos-27 --uefi ../uefi-sheng --skip-preflight > "$out/firmware.log" 2>&1
cp ../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd "$out/"
