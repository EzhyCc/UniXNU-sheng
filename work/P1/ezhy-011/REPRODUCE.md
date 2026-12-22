# EZHY-011 复现与移植指南

本文补上“别人拿到这个目录后，怎样做出一模一样的镜像、怎样移植到自己的机器”。先读 [`SOLUTION.md`](SOLUTION.md) 了解原理和各条失败路线的边界。

> 重要：本仓库刻意不包含 100 MB 级 `boot.img`、内核、UEFI FD 与日志。完整的端到端复现还需要下表列出的外部输入；其中 bf25 镜像和原厂 OS4 `boot.img` 是必需的，且不在本仓库。若你只有本仓库，能验证的是源码补丁、选择器汇编和打包脚本本身；生成最终镜像需要先准备好这些输入。

## 1. 基线与输入

### 1.1 源码基线

| 组件 | 提交 | 用途 |
| --- | --- | --- |
| `UniXNU` | `733ec93c4b6e41e9b08eef71c7062a9f4758418f` | 本次 uniXNU core/UEFI 菜单构建树；三个 `UniXNU-*.patch` 的基线 |
| `UniXNU-sheng` | `358df514adf25918951b6391954964776d215315` | 设备仓库（本次最终启动链未修改它） |
| `uefi-sheng` | `f8cd5789f33614fabee0901fbb512b050efbaa58` | `uefi-sheng-memorymap.patch` 的基线 |
| `kShimC`（仅 `outer-menu/` 用） | `KuriyamaMirai08/kShimC4sheng-3OS` `1a7620e` | kShimC 外层菜单替换方案；不是最终单镜像路径必需 |

参考构建树最初位于 WSL 的 `/root/sheng/ezhy-010`，其中同时有 `UniXNU/`、`uefi-sheng/`、已生成的 macOS payload 树和工具链。`pack.py` 硬编码了该路径；换机器时修改脚本顶部 `BUILD` 或准备同名路径。

### 1.2 未入库但必需/重要的输入

| 输入 | 大小 | SHA-256 | 从哪里来 |
| --- | --- | --- | --- |
| `bf25d70f…` 中文卡片镜像（donor） | 92,647,424 B | `bf25d70f535b6c97e7297b695fd2e9148b49c03b2b89f1f8c764fa37d032e8df` | EZHY-011 `cards` 阶段产物，本地 `cards/ezhy-011-bf25d70f535b-offline.img`；仓库未包含 |
| 原厂 OS4 `boot.img` | 100,663,296 B | `e6aa3b8fce9fa2c3090e98892091e63e59ac91190cc7d0a1ff75e5ae056126ae` | 机器本地的 `os4-stock-boot.img`（本机 `/mnt/c/SGL/kshimc-build/os4-stock-boot.img`） |
| EZHY-010 v4 回退镜像 | 125,317,120 B | `7150f4fb38caf9c0749ee3532b4c7ba0efbaa34f627f9520f2bb8b97a7dc1cb6` | 旧 kShimC 基线；需要时向项目持有者取得 |
| 樱花基底镜像 | 115,118,080 B | `9c2d5913891335586fcae78d164425bffb318cabe0df17c4216a28a1052e56b3` | 芯片名修复脚本 `build-chipname.py` 的输入；仓库未包含 |
| `bf25-native-os4` 固件 FD | 3,145,728 B | `9f8cc207402e1c4745183efe8551a4748abd35da703a183dae804db077e1d652` | 由补丁构建产生；本仓库未包含 |
| `macos-first` 固件 FD | 3,145,728 B | `9d7060c958c12bc790dbf763505a0252058ad1b8674badca53c331d12a5528cf` | 同上 |
| `cherry-blossom` 固件 FD | 3,145,728 B | `8a869b9e5ce2fd95e7da9f641fa58c4cc54dbc742aa013244d2dbf2773d0242d` | 同上 |
| `NativeSelector.bin` | 368 B | `bbda201e2e03f1449c1ede567f77e2956a8ef15112bc40ae3452a92a3f7821b5` | 仓库已有；由 `repro/build-selector.sh` 重建 |
| 归档中的 donor DTB SHA-256 | — | `e0bb2ed85501cbd45533402c46d829a90c16589d3328c585544cb5194b68ec15` | 由 donor 决定，pack 时校验 |

`pack.py` 还会读取构建树中的 `/root/sheng/ezhy-010/UniXNU/scripts` 和 macOS 输出树（用于 `unixnu.ramdisk` 的 FAT 编解码），所以仅安装 Python 和 mtools 不够，还需要完整的 EZHY-010 可构建环境。

### 1.3 硬件与系统

- Xiaomi Pad 6S Pro 12.4，`sheng` / SM8550，16 GB RAM / 1 TB UFS；最终链在 `boot_a` 上验证。
- 系统：macOS 27.3（26C5035r）+ 澎湃 OS 4。
- Fastboot 设备序列号只用于本机操作，不在仓库里当作通用配置。

### 1.4 这个归档能独立做到什么、不能独立做到什么

能独立复核的（本轮已做）：

- 从基线源码应用补丁（`git apply --check`）；
- 从 `NativeSelector.S` 重建 368 B 选择器；
- 在已有 donor、原厂 OS4 `boot.img`、已构建 FD 和 EZHY-010 构建树的前提下，运行 `pack.py` 得到与当日完全相同的镜像哈希；
- 在已有完整工具链和 EZHY-010 构建树的条件下，从基线 + 补丁重建 UEFI FD（结果见第 8 节）。

不能只靠本仓库从零完成的：

- **没有包含** `UniXNU` 完整源码树、EZHY-010 的 macOS payload/内核/FAT、bf25 donor 镜像和原厂 OS4 `boot.img`，也没有包含 12 GB 的本地构建树；
- `cards` 阶段的 `bf25d70f…` donor 需要 EZHY-010 v4 基线、macOS payload、ADB/DTB/vroot/trustcache/GPU addon 等输入；这些早期基础工作的完整重建材料不在本日启动器目录中；
- 所以本归档适合“把最终启动器实现搬进已有的可构建 EZHY/UniXNU 环境”，不是一份零依赖、双击即可生成整套 macOS+OS4 镜像的发行包。缺失输入及其哈希已列在第 1.2 节，便于向项目持有者取得或在既有构建树上继续。

## 2. 工具依赖

- WSL2 Ubuntu（或等价 Linux 构建机）和已配置好的 EZHY-010 构建树；
- `UNIXNU_TOOLCHAIN=/opt/unixnu-linux`；`JOBS=12`（可按机器调整）；
- Python 3.11+（`tomllib`）；
- `mtools`（`mtype`、`mcopy`）；
- `clang`、`llvm-objcopy`（选择器汇编）；
- 可选：`python3 -m pip install unicorn`（运行 `bf25-native-os4/check-selector.py` 做选择器分支仿真）；
- 可用的 `git` 和 `git apply`。

## 3. 复现已验证的 `bf25-native-os4`

### 3.1 准备干净的基线并应用源码补丁

> 不要在已有本地修改且无法回退的树上直接覆盖。以下命令假设 `/root/sheng/ezhy-010/UniXNU` 和 `uefi-sheng` 处于上表基线提交。

```bash
cd /root/sheng/ezhy-010
export ARCHIVE=/path/to/ezhy-011   # 本目录（含 repro/patches）

git -C UniXNU rev-parse HEAD      # 应为 733ec93c4b6e41e9b08eef71c7062a9f4758418f
git -C uefi-sheng rev-parse HEAD  # 应为 f8cd5789f33614fabee0901fbb512b050efbaa58

git -C UniXNU apply --check "$ARCHIVE/repro/patches/UniXNU-bf25-native-os4.patch"
git -C UniXNU apply         "$ARCHIVE/repro/patches/UniXNU-bf25-native-os4.patch"
git -C uefi-sheng apply --check "$ARCHIVE/repro/patches/uefi-sheng-memorymap.patch"
git -C uefi-sheng apply         "$ARCHIVE/repro/patches/uefi-sheng-memorymap.patch"
```

说明：

- 三个 `UniXNU-*.patch` 是**同一基线上的替代版本**，只能选一个应用；`bf25-native-os4` 是已验证基线。
- `UniXNU-bf25-native-os4.patch` 包含 8 个文件：`Boot.c`、`Cards.h`、`Config.c`、`Internal.h`、`Menu.c`、`NativeHyperOs.h`、`SharkyBootMenu.h`、`SharkyBootMenuFont.h`。它来自实际构建 overlay，不是从历史小脚本拼出来的。
- 早先 `bf25-native-os4/prepare-firmware.py` 是在已有 cards overlay 上做增量修改；如果你改用完整补丁，就不要再对已打好补丁的树运行它（相关 `replace_once` 会因找不到原文而断言失败）。
- 如果只是想读补丁或搬到别的源树，不要`git apply`两个变体；按 `SOLUTION.md` 第 3 节挑选需要的改动。

### 3.2 构建 UEFI 固件（3 MiB FD）

```bash
cd /root/sheng/ezhy-010/UniXNU
export UNIXNU_TOOLCHAIN=/opt/unixnu-linux JOBS=12
./unixnu build firmware --os macos-27 --uefi ../uefi-sheng --skip-preflight
cp ../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd \
   "$ARCHIVE/bf25-native-os4/SILICIUM_UEFI.fd"
```

构建输出应包含 `ENABLE_SECUREBOOT=1`（最终方案不需要关闭 Secure Boot）。产物应为 3,145,728 字节。

- 当日原始构建的 FD SHA-256 是 `9f8cc207402e1c4745183efe8551a4748abd35da703a183dae804db077e1d652`；本归档后在私有命名空间的基线副本上应用补丁重建，得到 `f1a6e790e662a519ca91062d4ed3c9d5b185aa8db6ec05d8d9a84d588b205838`，**不逐字节相同**。UEFIExtract 模块级比较显示唯一实际内容是 `PcdDxe` 的 PE32 中 8 字节 RSDS/PDB GUID 不同，其他模块一致；outer FV 的差异来自重新压缩。详见第 8 节。
- 因此：若要和当日已验证镜像的**精确哈希**一致，需使用当日原始 FD `9f8cc207…`；若用自己重建的 FD，打包后镜像哈希也会不同（本轮重建 FD 打出的镜像为 114,958,336 B、SHA-256 `2d866cfdc457561f9d104f003b4139203a592380f1815225044e0da0d948e665`；结构校验通过，但未做真机验证）。

### 3.3 构建选择器

```bash
cd "$ARCHIVE"
bash repro/build-selector.sh
# 输出应为：
# bbda201e2e03f1449c1ede567f77e2956a8ef15112bc40ae3452a92a3f7821b5  .../bf25-native-os4/NativeSelector.bin
```

`build-selector.sh` 的展开命令是：

```bash
python3 bf25-native-os4/make-selector.py bf25-native-os4
clang --target=aarch64-linux-gnu -c bf25-native-os4/NativeSelector.S -o /tmp/NativeSelector.o
llvm-objcopy -O binary /tmp/NativeSelector.o bf25-native-os4/NativeSelector.bin
```

不要用未链接/来路不明的选择器 bin 替换：早期由于 `ADR` 重定位问题有一个失败候选（`failed-unlinked-selector.verification.json`）。

### 3.4 放置两份输入并打包

```bash
# donor：必须与 pack.py 的 OLD_SHA 一致
cp /path/to/ezhy-011-bf25d70f535b-offline.img "$ARCHIVE/cards/"

# stock OS4 boot.img：pack.py 默认从 /mnt/c/SGL/kshimc-build/os4-stock-boot.img 读取
# 不在该位置时，可以复制到该路径，或改 pack.py 里的 stock_image 变量
cp /path/to/os4-stock-boot.img /mnt/c/SGL/kshimc-build/os4-stock-boot.img

cd "$ARCHIVE/bf25-native-os4"
rm -f ezhy-011-bf25-native-os4.img
python3 pack.py
sha256sum ezhy-011-bf25-native-os4.img
```

使用当日原始 FD 时预期：

```text
10f563064e4f7248369e887fdf4ccb2338d5a45b1b759a5f0b13dc2baa9a11b4  ezhy-011-bf25-native-os4.img
```

`pack.py` 同时写出 `ezhy-011-bf25-native-os4.verification.json`，包含 donor/stock/FD/DTB 哈希和 `hardware_tested` 字段（离线打包时为 `false`）。如果只改了 FD 或 UI，输出哈希会不同；**不要因为哈希不同就只改断言放行**，先看 verification JSON 的各项结构校验是否通过。

### 3.5 可选：选择器分支仿真

```text
python3 -m pip install unicorn
cd "$ARCHIVE/bf25-native-os4"
python3 check-selector.py ezhy-011-bf25-native-os4.img
```

`check-selector.py` 用 Unicorn 模拟 SPMI 寄存器和 `SHKY` 命中/未命中两条分支，验证选择器在两种情况下分别到达 stock 内核入口和追加的 UEFI 链。它不替代真机测试。

## 4. 复现 UI 变体

`macos-first` 与 `cherry-blossom` 的最终源码补丁已经包含 `native-hyperos` 动作、卡片 UI、条目顺序、默认项和（cherry 的）背景；构建时**用对应补丁替代** `UniXNU-bf25-native-os4.patch`，并同样应用 `uefi-sheng-memorymap.patch`。

如果已经按第 3 节应用过 `bf25-native-os4` 补丁，请先把 `UniXNU`/`uefi-sheng` 恢复到基线提交（`git -C ... restore .` 或换一份干净工作树），再应用 UI 变体补丁；三个 `UniXNU-*` 补丁不能叠加。

```bash
# 例：cherry-blossom
cd /root/sheng/ezhy-010
git -C UniXNU apply --check "$ARCHIVE/repro/patches/UniXNU-cherry-blossom.patch"
git -C UniXNU apply         "$ARCHIVE/repro/patches/UniXNU-cherry-blossom.patch"
git -C uefi-sheng apply --check "$ARCHIVE/repro/patches/uefi-sheng-memorymap.patch"
git -C uefi-sheng apply         "$ARCHIVE/repro/patches/uefi-sheng-memorymap.patch"

cd UniXNU
export UNIXNU_TOOLCHAIN=/opt/unixnu-linux JOBS=12
./unixnu build firmware --os macos-27 --uefi ../uefi-sheng --skip-preflight
cp ../uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd \
   "$ARCHIVE/cherry-blossom/SILICIUM_UEFI.fd"

cd "$ARCHIVE/cherry-blossom"
rm -f ezhy-011-cherry-blossom.img
python3 pack.py
```

预期 FD/镜像：

| 变体 | 使用的 UniXNU 补丁 | FD SHA-256 | 镜像 SHA-256 | 输入 donor/stock | 真机状态 |
| --- | --- | --- | --- | --- | --- |
| `bf25-native-os4` | `UniXNU-bf25-native-os4.patch` | `9f8cc207…` | `10f56306…` | `bf25d70f…` / `e6aa3b8f…` | 持久双启动已验证 |
| `macos-first` | `UniXNU-macos-first.patch` | `9d7060c9…` | `bf02256b…` | 同上 | 离线构建，未上机 |
| `cherry-blossom` | `UniXNU-cherry-blossom.patch` | `8a869b9e…` | `9c2d5913…` | 同上 | 已刷 `boot_a`、SSH 见 macOS，屏幕待确认 |

`macos-first` 的步骤把名字替换即可；`pack.py` 固定输出 `ezhy-011-macos-first.img` 或 `ezhy-011-cherry-blossom.img`。

历史说明：`macos-first/prepare-menu.py`、`cherry-blossom/prepare-wallpaper.py`、`bf25-native-os4/prepare-firmware.py` 和各自 `build-firmware.sh` 是当天在 WSL overlay 上实际执行过的增量脚本，依赖 `run.IBT0dx/upper` 等临时上层。它们保留作证据；在干净树上复现时用第 3/4 节的完整补丁 + 标准 firmware 构建即可，不要重复叠加这些脚本。

### 4.1 在樱花启动器上修复芯片名（当前 `boot_a`，2026-12-23）

基线是 **芯片修复前** 的樱花镜像 `ezhy-011-cherry-blossom.img`（SHA-256 `9c2d5913…`），不是旧 EZHY-010 v4。脚本只修改镜像内 macOS payload 的 ADT：给 `/product` 增加 `product-soc-name = "Qualcomm Snapdragon 8 Gen 2"`，然后重压 initrd / gzip / boot.img；选择器、OS4 主体、UEFI FD、DTB、菜单配置和背景不变。

```bash
cd "$ARCHIVE"
export EZHY_BUILD_ROOT=/root/sheng/ezhy-010
export EZHY_CHERRY_DIR="$ARCHIVE/cherry-blossom"

# 输入：$EZHY_CHERRY_DIR/ezhy-011-cherry-blossom.img（SHA-256 9c2d5913…）
python3 "$ARCHIVE/cherry-blossom/build-chipname.py"
sha256sum "$EZHY_CHERRY_DIR/ezhy-011-cherry-blossom-chipname.img"
```

脚本的路径默认值/覆盖项：

- `EZHY_BUILD_ROOT`：EZHY-010/UniXNU 构建树，默认 `/root/sheng/ezhy-010`；需要其中的 `UniXNU/scripts`（`unixnu.ramdisk`）和临时文件目录。
- `EZHY_CHERRY_DIR`：输入/输出目录，默认脚本所在目录。
- `EZHY_CHIP_BASE`：输入镜像，默认 `<cherry 目录>/ezhy-011-cherry-blossom.img`。
- `EZHY_CHIP_OUT`：输出镜像，默认 `<cherry 目录>/ezhy-011-cherry-blossom-chipname.img`。
- `bootimg` 优先从归档的 `outer-menu/source/packer/` 导入；该目录不存在时才回退到 `EZHY_KSHIM_PACKER`（默认旧构建机的 `/mnt/c/SGL/kshimc-build/kShimC/packer`）。

预期输出：

```text
镜像: 115,118,080 B, SHA-256 5e7654798254f53f9055edb99c9ef96a28a9675590419622f70f2a3689cb46fe
ADT:  19328 -> 19392 B
      old SHA-256 850c89e7513ebc12672033084b5366d0dac8af48afb7f80c00a6f7407d288dcc
      new SHA-256 d72231e4cb7f93fb972ae3e7790dd670ea2bb7b2016bc5db69f292768ca252a4
```

脚本把新 ADT 写入 `cherry-blossom/ezhy-011-cherry-blossom-chipname.adt`，同时写出 `ezhy-011-cherry-blossom-chipname.verification.json` 并逐项断言：解压/重压回读、ADT 仅一处属性差异、payload 其余字节不变、菜单配置不变、选择器/OS4/UEFI/DTB 不变、最终镜像不超过 176 MiB。真机记录见 `cherry-blossom/DEVICE_TEST_CHIPNAME_20261223.md`。

注意：旧的 `work/P1/ezhy-010/ezhy-010-boot_a-v5.img`（`ac6cb2c3…`，基于旧 EZHY-010 v4）已废弃，和本节的樱花基线无关，不要刷入当前设备。当前 `boot_a` 的芯片名修复版是 `ezhy-011-cherry-blossom-chipname.img`（`5e765479…`）；只回退芯片修复时使用樱花基底 `ezhy-011-cherry-blossom.img`（`9c2d5913…`）。

## 5. 设备写入和验收

**只有得到用户当轮明确授权后才执行；先读取设备信息并核对镜像哈希；只写 `boot_a`。**

```text
fastboot devices
fastboot getvar product          # product: sheng
fastboot getvar current-slot     # current-slot: a
Get-FileHash <candidate>.img -Algorithm SHA256   # 与记录比对

# 经授权后，仅写入 boot_a
fastboot flash boot_a <candidate>.img
fastboot reboot
```

验收步骤：

1. 冷启动出现 UniXNU 菜单；`bf25-native-os4` 基线是“小米澎湃 OS / macOS / Restart / 关机”，默认 15 秒；`macos-first`/`cherry` 是 macOS 优先、默认 xnu、15 秒。
2. 选一次“小米澎湃 OS”：预期先冷复位，然后直接进入 OS4 桌面，不再出现第二次菜单。
3. 之后普通重启：应重新回到菜单（选择器已在命中时清掉 `SHKY`）；再选 macOS，预期约 5 秒进入桌面。
4. **`fastboot boot` 只能做临时启动验证**：它不会写入分区，冷复位后运行的是已经刷写的 `boot_a`。所以“选 OS4 → 冷复位 → 选择器命中”的闭环必须刷 `boot_a` 才能验收，不能用 `fastboot boot` 替代。
5. 不要只凭 SSH 不可达判断失败；优先看屏幕/串口/USB/Fastboot/ADB 状态。本日曾因此过早回退一次。

**槽位重试耗尽**：多次失败/中断的 `fastboot boot` 后，即使已知可启动镜像也可能返回：

```text
Failed to load/authenticate boot image: Load Error
```

此时先查：

```text
fastboot getvar current-slot
fastboot getvar slot-unbootable:a
fastboot getvar slot-retry-count:a
```

本日实例中 `slot-retry-count:a` 为 0，用户授权后 `fastboot set_active a` 使 retry-count 恢复为 7（该命令也需要授权）。不要连续重试未知镜像；先恢复槽位状态，再继续实验。

## 6. 回退

- 从当前芯片名修复版回到樱花基底：只刷回 `cherry-blossom/ezhy-011-cherry-blossom.img`（SHA-256 `9c2d5913…`）；这会恢复 `Chip: Unknown`，但保留樱花启动器。
- 回到已验证的**单镜像**基线：重新刷 `bf25-native-os4` 镜像（SHA-256 `10f56306…`）。
- 回到旧 **kShimC 双系统基线**：刷 EZHY-010 v4（SHA-256 `7150f4fb…`）。
- 这些基线不要混用；`ezhy-010-boot_a-v5.img`（`ac6cb2c3…`）已废弃，不要使用；`macos-first`/`cherry` 是 UI 变体，回退时必须只动 `boot_a`。
- 旧 root、Data、GPT、其他分区没有在本日启动器工作中被改动；保持现状。

## 7. 移植到其他设备/其他 UniXNU 菜单

可搬的是**架构与选择器思路**，不是全部地址常量。修改前逐项核对：

1. **PMIC/SPMI**：`SDAM2_PPID`、magic cell、SPMI core/cnfg/obs/chn 基址、Arbiter v7 版本判断、EE owner。不同 SoC 必须重新查寄存器并从实机读取验证。
2. **一次性标记协议**：`SHKY` 是否与其他启动器/固件复用？本最终镜像移除了 kShimC，所以没有旧 `qcom_nv` 在同一链路里抢 SDAM2 `0x70` 的问题；若移植后仍保留 kShimC，必须确认它不会清/改写同一 cell。
3. **boot image 格式**：`pack.py` 假定 Android Boot Image v4、stock kernel 为 gzip/未压缩 ARM64 Image、支持 4 KiB 对齐；`patch_dualboot.py` 有格式断言。其他 header 版本或 lz4/zstd 需要改打包器。
4. **内存/分区预算**：参考机器 `boot_a` 0xC000000（192 MiB），本脚本预算 176 MiB；`combined_macos` 追加位置按 4 KiB/2 MiB 对齐。换机器要重新算偏移并保留所有边界断言。
5. **FD_BASE/FD_SIZE**：选择器默认 `0xA7100000` / `0x300000`，需与 UniXNU/uefi-sheng 的链接基础匹配。
6. **菜单配置和 UI**：`Cards.h` 固定 4 项且顺序敏感；大于/小于 4 项会退回默认 UI。分辨率、字体图集、label 需要重新生成/验证。
7. **测试顺序**：先离线 `git apply --check` → firmware 构建 → `pack.py` 回读 → `check-selector.py` 仿真 → 经授权 `fastboot boot`（仅看菜单/macOS）→ 刷 `boot_a` + 冷复位验证 OS4 闭环。不要跳过真机持久测试。

## 8. 本轮（2026-12-22 深夜及 2026-12-23 芯片修复复核）的验证记录

在把本目录提交到 `EzhyCc/UniXNU-sheng` 的 `project-management` 分支之前，做了以下**源码级/打包级复核，没有刷机或重启平板**：

1. 从实际构建 overlay 导出 3 份 UniXNU 补丁和 1 份 uefi-sheng 补丁；对基线仓库执行 `git apply --check`，全部通过（`UniXNU 733ec93…`、`uefi-sheng f8cd578…`）。
2. 用 `make-selector.py` + `clang --target=aarch64-linux-gnu -c` + `llvm-objcopy -O binary` 重新汇编，`NativeSelector.bin` 与归档文件逐字节一致，SHA-256 为 `bbda201e…`。
3. 把归档中的 `pack.py`、`patch_dualboot.py`、`source/packer/` 复制到临时 WSL 目录，配上原有 donor、stock 和对应 FD，分别重打三个镜像：
   - `bf25-native-os4` → `10f563064e4f7248369e887fdf4ccb2338d5a45b1b759a5f0b13dc2baa9a11b4`
   - `macos-first` → `bf02256b551060ad0b39605ef929767190f20b4278bf170340dfdb3137bc6d95`
   - `cherry-blossom` → `9c2d5913891335586fcae78d164425bffb318cabe0df17c4216a28a1052e56b3`
   三者都与当日原始产物的 SHA-256 完全一致。
4. `git apply` 应用两补丁后，在私有 mount namespace + overlay 中重新构建 `bf25-native-os4` UEFI FD（使用 `/opt/unixnu-linux` 工具链）：
   - 构建成功（exit 0），输出 3,145,728 B，SHA-256 `f1a6e790e662a519ca91062d4ed3c9d5b185aa8db6ec05d8d9a84d588b205838`；与原始 FD `9f8cc207…` 不逐字节相同。
   - UEFIExtract 展开后比较：唯一叶子差异是 `PcdDxe` 的 PE32 中 `RSDS` PDB GUID 这 8 个字节（body 偏移 0x7298..0x729f）；其余模块相同，外层 FV 因重新压缩而出现大段差异。
   - 用该重建 FD 重跑 `bf25-native-os4/pack.py`，结构/回读断言全部通过，输出 114,958,336 B、SHA-256 `2d866cfdc457561f9d104f003b4139203a592380f1815225044e0da0d948e665`（未刷机）。
   - 该步骤只验证 UEFI firmware 源码补丁可构建且与原始固件只差 PDB GUID；没有重新构建 XNU 内核，也没有刷设备。
5. `check-selector.py` 因当前 WSL Python 环境未安装 `unicorn` 未运行；原始构建环境的验证记录见 `bf25-native-os4/selector-disassembly.txt` 与现有 verification JSON。
6. 芯片名修复脚本归档后在临时环境用原始樱花基底镜像重跑：输出镜像 SHA-256 为 `5e7654798254f53f9055edb99c9ef96a28a9675590419622f70f2a3689cb46fe`，校验 JSON 与真机使用的版本逐字节一致（`7cfe89a8…`）；未刷机。

**未完成、需真机/后续确认的事项**：完整重跑 XNU/UEFI payload 的端到端构建（需要完整 EZHY-010 工具链和 macOS payload）；`check-selector.py` 仿真；樱花版屏幕表现/默认倒计时；长期稳定性。不要把本归档中的“打包复现”理解为“未刷机就完成了真机验证”。
