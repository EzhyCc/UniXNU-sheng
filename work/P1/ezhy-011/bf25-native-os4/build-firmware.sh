set -eu
out=$1
base=/root/sheng/ezhy-010
old=/root/sheng/ezhy-011/run.IBT0dx/upper
tmp=$(mktemp -d /root/sheng/ezhy-011/bf25-native.XXXXXX)
mkdir "$tmp"/upper "$tmp"/work "$tmp"/merged
mount --make-rprivate /
mount -t overlay overlay -o "lowerdir=$old:$base,upperdir=$tmp/upper,workdir=$tmp/work" "$tmp/merged"
mount --bind "$tmp/merged" "$base"
cd "$base"
python3 "$out/prepare-firmware.py" "$out"
git -C UniXNU diff -- package/UniXNUPkg/Library/UniXNULib/{Boot.c,Config.c,Internal.h} > "$out/native-action.patch"
cd UniXNU
export UNIXNU_TOOLCHAIN=/opt/unixnu-linux JOBS=12
./unixnu build firmware --os macos-27 --uefi ../uefi-sheng --skip-preflight > "$out/firmware.log" 2>&1
cp ../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd "$out/"
