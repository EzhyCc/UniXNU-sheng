set -eu
if [ "$(readlink /proc/self/ns/mnt)" = "$(readlink /proc/1/ns/mnt)" ]; then
  echo "refusing to mount outside a private namespace; run: unshare -m bash $0" >&2
  exit 1
fi
cd /root/sheng
base=$(readlink -f shared/work/P1/ezhy-011/dsh-silent)
cards=$(readlink -f shared/work/P1/ezhy-011/cards)
stage=$(readlink -f shared/work/P1/ezhy-011/dsh-stage)
mkdir -p "$base"
tmp=$(mktemp -d /root/sheng/ezhy-011/silent.XXXXXX)
mkdir "$tmp"/{upper,work,merged}
mount --make-rprivate /
mount -t overlay overlay -o lowerdir=/root/sheng/ezhy-011/run.IBT0dx/upper:/root/sheng/ezhy-010,upperdir=$tmp/upper,workdir=$tmp/work "$tmp/merged"
mount --bind "$tmp/merged" /root/sheng/ezhy-010
cd ezhy-010
python3 "$cards/diagnose.py"
python3 "$cards/abl.py"
python3 "$cards/auth.py"
python3 "$stage/stage.py"
python3 "$base/silent.py"
git -C UniXNU diff -- package > "$base/menu.patch"
cd UniXNU
export UNIXNU_TOOLCHAIN=/opt/unixnu-linux JOBS=12
export UNIXNU_FIRMWARE_DEFINES=ENABLE_SECUREBOOT=0
./unixnu build firmware --os macos-27 --uefi ../uefi-sheng --skip-preflight > "$base/firmware.log" 2>&1
grep -q -- '-D ENABLE_SECUREBOOT=0' "$base/firmware.log"
cp ../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd "$base/"
cp "$cards/pack.py" "$base/"
cd ..
python3 -B "$base/pack.py"
