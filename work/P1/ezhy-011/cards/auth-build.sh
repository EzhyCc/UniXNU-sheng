set -eu
cd /root/sheng
base=$(readlink -f shared/work/P1/ezhy-011/cards)
out=$base/auth
mkdir -p "$out"
tmp=$(mktemp -d /root/sheng/ezhy-011/auth.XXXXXX)
mkdir "$tmp"/{upper,work,merged}
mount --make-rprivate /
mount -t overlay overlay -o lowerdir=/root/sheng/ezhy-011/run.IBT0dx/upper:/root/sheng/ezhy-010,upperdir=$tmp/upper,workdir=$tmp/work "$tmp/merged"
mount --bind "$tmp/merged" /root/sheng/ezhy-010
cd ezhy-010
python3 "$base/diagnose.py"
python3 ../shared/work/P1/ezhy-011/cards/abl.py
python3 ../shared/work/P1/ezhy-011/cards/auth.py
git -C UniXNU diff -- package > "$out/menu.patch"
cd UniXNU
export UNIXNU_TOOLCHAIN=/opt/unixnu-linux JOBS=12
./unixnu build firmware --os macos-27 --uefi ../uefi-sheng --skip-preflight > "$out/firmware.log" 2>&1
grep -aq 'Load SB' ../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/AARCH64/UniXNU.efi
cp ../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd "$out/"
cp "$base/pack.py" "$out/"
cd ..
python3 -B "$out/pack.py"