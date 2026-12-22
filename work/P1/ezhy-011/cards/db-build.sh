set -eu
cd /root/sheng
base=$(readlink -f shared/work/P1/ezhy-011/cards)
out=$base/db
mkdir -p "$out"
tmp=$(mktemp -d /root/sheng/ezhy-011/db.XXXXXX)
mkdir "$tmp"/{upper,work,merged}
mount --make-rprivate /
mount -t overlay overlay -o lowerdir=/root/sheng/ezhy-011/auth.U0UtzQ/upper:/root/sheng/ezhy-011/run.IBT0dx/upper:/root/sheng/ezhy-010,upperdir=$tmp/upper,workdir=$tmp/work "$tmp/merged"
mount --bind "$tmp/merged" /root/sheng/ezhy-010
cd ezhy-010
python3 "$base/db.py"
git -C UniXNU diff -- package > "$out/menu.patch"
sed -i 's/RngLib|DXE_DRIVER DXE_RUNTIME_DRIVER[[:space:]]*$/RngLib|DXE_DRIVER DXE_RUNTIME_DRIVER UEFI_APPLICATION/' uefi-sheng/Silicon/Silicium/SiliciumPkg/Library/DxeRngLib/DxeRngLib.inf
cd UniXNU
export UNIXNU_TOOLCHAIN=/opt/unixnu-linux JOBS=12
./unixnu build firmware --os macos-27 --uefi ../uefi-sheng --skip-preflight > "$out/firmware.log" 2>&1
fv=../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB
grep -aq 'UEFI db / SHA-256' "$fv/AARCH64/UniXNU.efi"
cmp "$fv/AARCH64/SecurityStubDxe.efi" /root/sheng/ezhy-011/auth.U0UtzQ/upper/uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/AARCH64/SecurityStubDxe.efi
cp "$fv/FV/SILICIUM_UEFI.fd" "$out/"
cd ..
python3 "$base/db-pack.py"