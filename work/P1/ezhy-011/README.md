# EZHY-011 启动器替换归档（2026-12-22；含 2026-12-23 芯片名修复）

本目录归档 2026-12-22 围绕小米 Pad 6S Pro 12.4（`sheng` / SM8550）启动器的全部主要代码改动、构建/打包脚本、诊断脚本和验证清单，并包含 2026-12-23 在此基础上完成的 ADT 芯片名修复。大体积的 `boot_a` 镜像、UEFI FD、内核与构建日志未提交；对应大小和 SHA-256 记录在下文，原理由见 `docs/HANDOFF.md` 的 EZHY-011 条目。

- 问题、根因与最终解决思路：[SOLUTION.md](SOLUTION.md)
- 从源码补丁到打包的复现/移植步骤：[REPRODUCE.md](REPRODUCE.md)
- 完整源码补丁与选择器重建脚本：[repro/](repro/)

- 任务：EZHY-011（启动器替换；目标是不再依赖旧 kShimC 外层菜单，同时保留 macOS 与澎湃 OS 4 双启动）
- 归档日期：2026-12-22（Asia/Shanghai）；芯片名修复追加：2026-12-23
- 设备：Xiaomi Pad 6S Pro 12.4，`sheng`，SM8550，16 GB RAM / 1 TB UFS
- 系统：macOS 27.3（26C5035r）+ 澎湃 OS 4
- 基线源码：UniXNU `733ec93`、UniXNU-sheng 设备树 `358df51`（当日启动器工作起点）；外层 UI 基准 kShimC `1a7620e`

> 目录内的子 README、验证 JSON 和补丁是**当时的阶段快照**，状态以本文件末尾的“当前状态”和项目根 `docs/HANDOFF.md` 的最新记录为准。

## 当前状态（截至归档时）

2026-12-22 当天已经完成一轮可持久化的单镜像启动器替换：

- **已真机持久验证的合并版镜像** `ezhy-011-bf25-native-os4.img`
  - 大小 `114,958,336` 字节
  - SHA-256 `10f563064e4f7248369e887fdf4ccb2338d5a45b1b759a5f0b13dc2baa9a11b4`
  - 做法：复用中文卡片菜单镜像 `bf25d70f…` 的 macOS 快速链与嵌入布局，在 UniXNU UEFI 菜单里加入澎湃 OS 4 原生入口（一次性 PMIC 启动标记 + 冷复位 + 原厂内核选择器）。
  - 用户实测并确认：已写入 `boot_a` 后，选一次“澎湃 OS”并重启后直接进入 OS4 桌面，不再出现第二次菜单；普通重启后选 macOS，约 5 秒进入桌面。
  - 这是当天的**已验证基线（VERIFIED）**，也是目前“去掉旧 kShimC 外层菜单”的可用方案。
- **已离线构建、未上机的 macOS 优先版** `ezhy-011-macos-first.img`
  - 大小 `114,958,336` 字节
  - SHA-256 `bf02256b551060ad0b39605ef929767190f20b4278bf170340dfdb3137bc6d95`
  - 菜单顺序：macOS、澎湃 OS、重启、关机；默认 macOS，15 秒。
- **樱花背景基底镜像（芯片名修复前）** `ezhy-011-cherry-blossom.img`
  - 大小 `115,118,080` 字节
  - SHA-256 `9c2d5913891335586fcae78d164425bffb318cabe0df17c4216a28a1052e56b3`
  - 2026-12-22 23:34 +08:00 曾只写入 `boot_a` 并重启，SSH 已确认 macOS 27.3（26C5035r）上线；**尚未得到用户对樱花菜单画面、默认 15 秒倒计时以及无输入默认选择的确认**。
  - 2026-12-23 00:47 起由 `ezhy-011-cherry-blossom-chipname.img` 取代为当前 `boot_a`；本镜像保留作回退基线。
- **当前 `boot_a`（2026-12-23 00:47 起）**：芯片名修复版 `ezhy-011-cherry-blossom-chipname.img`
  - 大小 `115,118,080` 字节
  - SHA-256 `5e7654798254f53f9055edb99c9ef96a28a9675590419622f70f2a3689cb46fe`
  - 基于 `ezhy-011-cherry-blossom.img`（`9c2d5913…`），只在镜像内 macOS payload 的 ADT `/product` 节点增加 `product-soc-name = "Qualcomm Snapdragon 8 Gen 2"`。
  - 用户当轮授权后，2026-12-23 00:47 只写入 `boot_a` 并重启；SSH 确认 macOS 27.3 (26C5035r) 上线，`system_profiler SPHardwareDataType` 显示 `Chip: Qualcomm Snapdragon 8 Gen 2`，`ioreg` 读到同名属性。选择器、OS4 主体、UEFI FD、DTB、菜单配置和樱花背景保持不变。
  - 樱花菜单画面与 15 秒默认倒计时仍需用户目视确认。其他分区、旧 root、Data、GPT 未在本轮改动。
- **回退**：
  - 回退芯片名修复、回到樱花基底：只把 `boot_a` 刷回 `work/P1/ezhy-011/cherry-blossom/ezhy-011-cherry-blossom.img`（SHA-256 `9c2d5913…`）。
  - 回退到已真机验证的单镜像合并版：`work/P1/ezhy-011/bf25-native-os4/ezhy-011-bf25-native-os4.img`（SHA-256 `10f56306…`，本地 114,958,336 B）。
  - 回到旧 kShimC 双系统基线：EZHY-010 v4 `ezhy-010-boot_a-v4.img`（SHA-256 `7150f4fb38caf9c0749ee3532b4c7ba0efbaa34f627f9520f2bb8b97a7dc1cb6`，125,317,120 B）。

## 当天路线与关键结果

1. **统一 UniXNU 图形菜单 + 直接引导 Android（早期路线）**
   - 从 EZHY-010 v4（kShimC + 内层 UniXNU）改成单一 `boot.img` 的统一卡片菜单；`cards/` 里是中文卡片 UI 与诊断分支。
   - 原厂 Android 内核在 UEFI `LoadImage` 被拒：`Access Denied (0xF)`；实机读到 `SecureBoot=1 / SetupMode=0`，`db` 是 Microsoft Windows Production PCA 2011 与 Windows UEFI CA 2023。
   - DSH 的 `dsh-nosb` 关闭该固件的 Secure Boot 后 `LoadImage` 通过，`dsh-trace` / `dsh-stage` / `dsh-silent` 依次定位到 `StartImage` 阶段；静音 `ConOut` 后仍停在 `BOOT: StartImage`，该路线停止。
   - 结论：不能在未处理 Secure Boot 信任链的情况下，用 UniXNU 菜单内的 `LoadImage`/`StartImage` 直接启动原厂澎湃 OS 4 内核。

2. **PMIC 一次性标记 + BootShim 直接跳原厂内核（`hyperos/`）**
   - 按同机型上游 SharkyWoA/UEFI-sheng 的做法：UEFI 菜单写 PMK8550 SDAM2 `SHKY` magic 后冷复位，BootShim 下次启动消费 magic 并跳 stock 内核。
   - 离线镜像 `ezhy-011-dualboot-offline.img`（142,708,736 B，SHA-256 `9a3e5aa3…`）刷入后反复停在小米 Logo、重启，未见菜单；根因未定。
   - **不要再次刷写 `9a3e5aa3…`**；该路线只保留作失败证据，已回退。

3. **kShimC 外层菜单替换（`outer-menu/`）**
   - 保留已验证的 kShimC 分发链，只替换其 4 MiB `Attached Shim`：主菜单改用 Sharky/幻梦卡片渲染器，其余系统载荷逐字节保持不变。
   - 用户确认：首版能显示菜单并进入 OS4；修正缺字版能进入 macOS；焦点优化版改为局部重绘；`f155bbb8…` 把 macOS 内层倒计时改 0 后，同一临时镜像分别进入 macOS 与 OS4 桌面。
   - 后续因 macOS 启动速度（约 32 秒）和架构收敛，转向 bf25 的快速 macOS 链；外层菜单仅作为已验证的阶段性方案保留。

4. **bf25 快速 macOS 链 + 原生 OS4 入口（`bf25-native-os4/`）**
   - 在 bf25 原菜单/固件基础上新增 `NativeHyperOs` 动作和 `NativeSelector.S`；OS4 通过原生冷复位入口启动，不经过 Android EFI stub。
   - 离线镜像 SHA-256 `10f56306…`；写入 `boot_a` 后用户验证双系统持久启动（见“当前状态”）。这是当天最终可用的启动器替换结果。

5. **UI 变体：macOS 优先与樱花背景（`macos-first/`、`cherry-blossom/`）**
   - 仅调整菜单顺序/默认项/背景与固件配置，保持已验证的 OS4 原生入口和 macOS 载荷。
   - `macos-first` 构建通过、未上机；`cherry-blossom` 已刷 `boot_a` 并重启，SSH 已见 macOS 上线，屏幕表现待用户确认。

## 2026-12-23 芯片名显示修复

- **现象**：平板 macOS 的“关于本机”/`system_profiler SPHardwareDataType` 显示 `Chip: Unknown`；`ioreg` 只有 `unique-chip-id`、`chip-id`，没有 `product-soc-name`。
- **根因**：启动镜像内 macOS payload 的 ADT `/product` 节点没有 `product-soc-name`；芯片信息原本可以像 P1-01 一样通过这个属性显示，与内核/驱动识别无关。
- **修复**：基于当天最新的樱花启动器镜像 `ezhy-011-cherry-blossom.img`（`9c2d5913…`），只用 `build-chipname.py` 修改 ADT，增加 `product-soc-name = "Qualcomm Snapdragon 8 Gen 2"`；ADT 从 19328 增加到 19392 字节（SHA-256 `d72231e4cb7f93fb972ae3e7790dd670ea2bb7b2016bc5db69f292768ca252a4`），再重压 initrd 和镜像。选择器、OS4 主体、UEFI FD、附加 DTB、启动器菜单配置和樱花背景逐字节保持不变。
- **结果**：`ezhy-011-cherry-blossom-chipname.img`（115,118,080 字节，SHA-256 `5e765479…`）已写入 `boot_a` 并通过 SSH 真机确认 `Chip: Qualcomm Snapdragon 8 Gen 2`、`ioreg` 的 `product-soc-name` 属性。测试记录和逐项校验见 `cherry-blossom/DEVICE_TEST_CHIPNAME_20261223.md`、`cherry-blossom/ezhy-011-cherry-blossom-chipname.verification.json`。
- **不要使用旧候选**：`work/P1/ezhy-010/ezhy-010-boot_a-v5.img`（SHA-256 `ac6cb2c3…`）基于旧 EZHY-010 v4，不是当前樱花启动器链的镜像；它曾误覆盖 `boot_a`，现已废弃，不要刷入当前设备。
- 镜像文件、`.adt` 二进制未入库（体积/设备数据原因）；构建脚本 `cherry-blossom/build-chipname.py`、验证 JSON 和真机记录已入库。复现命令见 [`REPRODUCE.md`](REPRODUCE.md) 第 4.1 节。

## 目录说明

| 路径 | 内容 |
| --- | --- |
| `cards/` | 中文卡片 UI 与诊断分支：`adapt.py`、`menu.patch`、`abl/`、`auth/`、`early/`、`db/`、`pk-kek/`、`diagnose.py` 等；`cards/menu.png` 为预览图。 |
| `dsh-nosb/`、`dsh-trace/`、`dsh-stage/`、`dsh-silent/` | DSH 的 Secure Boot 关闭、ConOut/启动阶段诊断补丁与打包脚本。 |
| `hyperos/` | SDAM2 `SHKY` + `HyperOsReset.efi` + `BootShim.Dualboot.S` 的原生重启路线；`BootShim.Dualboot.bin`、`HyperOsReset.efi` 仅作小输入保留。 |
| `outer-menu/` | kShimC 外层幻梦 UI。`source-overlay/` 是相对 kShimC `1a7620e` 的 11 个改动/新增文件，`source-tracked.patch` 是其中的文本 diff；`source/packer/` 为打包所需的最小 `packer` 文件；`source/LICENSE` 为 GPL-3.0。`pack*.py` 以本地 EZHY-010 基线镜像为输入，基线不在本仓库。 |
| `bf25-native-os4/` | 最终验证的合并版：`NativeHyperOs.h`、`NativeSelector.S`、`native-action.patch`、`pack.py`、`prepare-firmware.py`、校验 JSON。 |
| `macos-first/` | macOS 优先菜单候选的 `prepare-menu.py`、`pack.py`、校验 JSON。 |
| `cherry-blossom/` | 樱花背景：`prepare-wallpaper.py`、`encode-wallpaper.py`、`pack.py`、`BootWallpaper*.h`、实际渲染预览 `menu-preview.png`、校验 JSON；另有芯片名修复脚本 `build-chipname.py`、`ezhy-011-cherry-blossom-chipname.verification.json` 和真机记录 `DEVICE_TEST_CHIPNAME_20261223.md`。 |
| `GITHUB_RESEARCH_20261222.md` | 当日查到的 SharkyWoA/UEFI-sheng、UniXNU-zizhan 相关上游方案与行号。 |
| `SOLUTION.md` | 问题时间线、每条失败路线的证据、最终选择器方案和移植时的设备相关常量。 |
| `REPRODUCE.md` | 基线提交、外部输入哈希、补丁应用、firmware 构建、选择器汇编、三种镜像打包和设备验证步骤。 |
| `repro/patches/` | 3 个 UniXNU 变体完整补丁 + 1 个 uefi-sheng 内存图补丁；`repro/build-selector.sh` 可重现 368 B 选择器。 |
| 根目录其余脚本/补丁 | 更早的统一菜单离线打包和补丁入口（`firmware.sh`、`pack.py`、`patch.py`、`menu.patch`、`memory.patch`）。 |

## 关键镜像与哈希（镜像本身未入库）

| 镜像/候选 | 大小（B） | SHA-256 | 状态 |
| --- | --- | --- | --- |
| `ezhy-011-bf25-native-os4.img` | 114,958,336 | `10f563064e4f7248369e887fdf4ccb2338d5a45b1b759a5f0b13dc2baa9a11b4` | **VERIFIED**（持久双启动，用户反馈） |
| `ezhy-011-macos-first.img` | 114,958,336 | `bf02256b551060ad0b39605ef929767190f20b4278bf170340dfdb3137bc6d95` | BUILD_PASS，未上机 |
| `ezhy-011-cherry-blossom.img` | 115,118,080 | `9c2d5913891335586fcae78d164425bffb318cabe0df17c4216a28a1052e56b3` | 芯片修复前的樱花基底/回退镜像；画面/倒计时待确认 |
| `ezhy-011-cherry-blossom-chipname.img` | 115,118,080 | `5e7654798254f53f9055edb99c9ef96a28a9675590419622f70f2a3689cb46fe` | **当前 `boot_a`**；真机验证芯片名显示，菜单视觉待确认 |
| `ezhy-011-v4-huanmeng-menu-xnu-direct.img` | 125,317,120 | `f155bbb872dd47eef0406f26b42823b8ba4be48061b8bcdb3bf8c3d9c1eb5009` | 临时启动 VERIFIED（macOS + OS4）；未作为持久基线 |
| `ezhy-011-v4-huanmeng-menu-focus.img` | 125,317,120 | `d1d7e9b0cb790978351051fae104a0718e321aa0c96d1826cb65cfa32ec0578b` | 离线构建，焦点版本未单独上机 |
| `ezhy-011-v4-huanmeng-menu.img` | 125,317,120 | `5c255d916216e378fd5d2eca0af8f233f4be4c646dcc0f432ba3fa105f7f3856` | 首版外层 UI；用户确认可进 OS4 |
| `ezhy-011-v4-huanmeng-menu-uefi-ab.img` | 125,317,120 | `cbec1a6e1ab2079833031ab2773982ee0d248d857be8a00626442760d6daac64` | A/B 诊断，未得出结论 |
| `ezhy-011-dualboot-offline.img` | 142,708,736 | `9a3e5aa33a7583e81a4562d04eaff98a2d48f78f5c59eb3e69f2ea7be31051f7` | 失败，小米 Logo 反复重启；禁止复刷 |
| `ezhy-010-boot_a-v4.img` | 125,317,120 | `7150f4fb38caf9c0749ee3532b4c7ba0efbaa34f627f9520f2bb8b97a7dc1cb6` | 旧 kShimC 基线/回退 |

更多中间诊断版本（`cards/abl`、`cards/auth`、`cards/db`、`cards/pk-kek`、`dsh-*` 等）的哈希见各子目录的校验 JSON、README 以及共享记录 `docs/HANDOFF.md` / `docs/TASKS.md`。此处不复述所有已失效分支。

## 复现与使用说明

1. 最简复现路径见 [`REPRODUCE.md`](REPRODUCE.md)：完整源码补丁在 `repro/patches/`，选择器用 `repro/build-selector.sh` 重建，三份 `pack.py` 的输入哈希和预期输出哈希都已列出。已复核：补丁 `git apply --check` 通过，归档的 `pack.py` 重打三个镜像均可复现原始 SHA-256；`cherry-blossom/build-chipname.py` 在归档后的临时环境重跑也得到原始 `5e765479…` 镜像和相同校验 JSON。
2. 这些脚本是在 WSL/Linux 构建机上对 `/root/sheng/ezhy-010`（UniXNU、uefi-sheng、工具链和既有 EZHY-010 基线）执行的，路径写死在部分脚本里；换机器时需要改成本地路径。bf25 donor 镜像、原厂 OS4 `boot.img`、构建树和工具链不在仓库中（原因和哈希见 `REPRODUCE.md` 第 1 节）。
3. `outer-menu/source-overlay/` 需复制到干净的 kShimC 工作树（基址 `1a7620e`），再按 `outer-menu/README.md` 构建；`source-tracked.patch` 可用于核对已跟踪文件的改动。仅覆盖目录里的 11 个文件，不代表完整 kShimC 源码。
4. 任何设备写入都必须重新获得用户当轮明确授权；本归档不构成刷写指令。

## 仍需跟进

- 等待用户确认当前芯片名修复版樱花菜单：背景显示、macOS 优先顺序、15 秒倒计时以及 15 秒无输入是否默认进入 macOS。
- 若芯片名版菜单视觉有问题，先只回退到樱花基底 `9c2d5913…`；再考虑 `10f56306…`（最近单镜像 VERIFIED）或 `7150f4fb…`（旧 kShimC 双系统基线），不要把它们混为同一个基线。
- 尚未重新验证或已明确阻塞的方向：Secure Boot 下 UEFI 直接启动原厂 Android（0xF）；`dsh-silent` 的 ConOut 静音（仍停 `StartImage`）；`HyperOsReset` BootShim 路线（`9a3e5aa3…` 小米 Logo 重启，根因未知）。
- 镜像、构建树和日志中的大文件继续由本机项目目录保留，不纳入 Git。

## 来源与许可

见同目录 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。本归档只做整理与汇总；上游代码、文件名、作者署名和许可证继续按原项目保留。
