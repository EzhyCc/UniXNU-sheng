# EZHY-011 启动器：问题、根因和最终解决思路

本文件回答三个问题：

1. 2026-12-22 这天启动器到底卡在什么地方、最后怎么跑起来的；
2. 哪些弯路有明确证据，后来者不要再走；
3. 如果要“搬轮子”，应复制哪些文件、需要改哪些设备相关常量、如何验证。

最终验证基线是 `bf25-native-os4/ezhy-011-bf25-native-os4.img`，SHA-256 `10f563064e4f7248369e887fdf4ccb2338d5a45b1b759a5f0b13dc2baa9a11b4`（114,958,336 字节）。详见根目录 [`README.md`](README.md)。

---

## 1. 最终方案一句话

**不要把原厂澎湃 OS 4 内核当成 EFI 程序从 UniXNU 菜单里 `LoadImage/StartImage`；而是把原厂 OS4 `boot.img` 作为基础，放一个 368 B 的 `NativeSelector` 在 kernel 入口。UniXNU 菜单里的“小米澎湃 OS”只是一个 `native-hyperos` 动作：写 PMIC SDAM2 的一次性 `SHKY` 标记，然后冷复位。重启后选择器看到标记就直接跳原厂内核；没看到标记就跳到镜像尾部追加的、已验证的 bf25 macOS 启动链。**

这条路径同时绕开了 Secure Boot 对原厂未签名 EFI 的拦截，也避免了旧 BootShim 设计在小米 Logo 反复重启的问题。

### 1.1 最终布局（已验证的 `bf25-native-os4`）

`boot.img`（Android Boot Image v4 容器，沿用 stock OS4 头；实际 `boot_a` 分区 192 MiB，打包脚本按 176 MiB 预算校验）：

```text
偏移 0          v4 header（stock OS4）
偏移 0x1000     解压后的 kernel 区，逻辑上为：
                  [NativeSelector 368 B]
                  [stock OS4 kernel 正文（选择器之后字节与 stock 完全一致）]
                  [bf25 macOS 链：336 B 原 BootShim 头 + 3 MiB SILICIUM_UEFI.fd + UNXNFAT1 macOS FAT]
                  （上面整体被 gzip 压缩；gzip 流后面跟兼容的 DTB）
```

关键数值（来自 `bf25-native-os4/ezhy-011-bf25-native-os4.verification.json`）：

| 项 | 值 |
| --- | --- |
| 输出大小 | 114,958,336 B |
| 解压后 kernel 大小 | 144,703,488 B |
| stock kernel 入口偏移 | 42,336,256 |
| 追加的 macOS 链偏移 | 47,443,968 |
| NativeSelector 大小 | 368 B |
| UEFI FD | 3,145,728 B（SHA-256 `9f8cc207…`，随变体不同） |
| boot_a 实际分区大小 | `0xC000000` = 192 MiB |
| 打包脚本预算 | 176 MiB（`BUDGET`） |
| 最终镜像大小 | 约 109.6 MiB |

### 1.2 两条启动路径

```text
ABL 正常启动 boot_a（stock OS4 boot image 容器）
  └─ kernel 入口 NativeSelector
      ├─ SDAM2(PPID 0x085, cell 0x70) == 0x594B4853 ("SHKY")
      │     → 清 magic → 分支到 stock OS4 kernel 入口，x0..x3 原样保留
      └─ 未命中
            → 分支到镜像尾部的 bf25 macOS 链（原 BootShim + UniXNU UEFI + FAT）
                  → UniXNU 卡片菜单
                       ├─ macOS / xnu：正常走 macOS 负载
                       └─ 小米澎湃 OS（type=action, action=native-hyperos）
                            → 写 SDAM2 SHKY → gRT->ResetSystem(EfiResetCold)
                            → 重启后回到上面的“命中”分支 → OS4
```

所以“选澎湃 OS”是一次**写标记 + 冷复位**，OS4 实际由选择器直接交回原厂内核；不是 UEFI 执行 Android EFI。选择器在命中时会清掉 magic，因此下一次普通重启会重新回到 UniXNU 菜单（可在菜单再选 macOS/OS4）。

### 1.3 最终的菜单集成点

- `UniXNU/package/UniXNUPkg/Library/UniXNULib/Internal.h`：`UNIXNU_ACTION` 枚举新增 `UniXNUActionNativeHyperOs`。
- `Config.c`：解析 `type = "action"` 的 `action = "native-hyperos"`。
- `Boot.c`：`RunAction` 中处理 `native-hyperos` 动作。
- `NativeHyperOs.h`：SPMI Arbiter v7 查 PPID `0x085`、定位 EE0 的 APID、写/回读 SDAM2 `0x70..0x73` 为 `SHKY`，最后调用标准 `gRT->ResetSystem(EfiResetCold, ...)`。
- `unixnu.toml`：把原来的 Android 条目（`type="linux"`、`path="Payloads/android.efi"`、`dtb="firmware"`）替换为：
  ```toml
  type = "action"
  action = "native-hyperos"
  ```
  条目 id 仍是 `android`，菜单顺序、默认项和 15 秒超时不变。`bf25-native-os4/pack.py` 用等长替换（尾部补空格）保证 FAT 内其他数据不动。
- 菜单 UI 的 `RenderCards` 要求正好 4 个条目，且 id 顺序为 `android, xnu, reset, shutdown`；不满足时自动退回原有 LVGL 菜单。`macos-first` 和 `cherry-blossom` 用补丁把顺序改成 `xnu, android, reset, shutdown` 并把默认项设为 `xnu`，同时调整 `Cards.h` 的标签/图标顺序。

### 1.4 选择器关键细节（设备相关，移植时必须核对）

- magic：`SHKY` = `0x594B4853`（小端 `"SHKY"`）。
- PMIC：PMK8550 SDAM2，PPID `0x085`，cell 起始 `0x70`；SPMI Arbiter v7 要求 owner/EE 为 0。
- SPMI MMIO：core `0x0C400000`、cnfg `0x0C42D000`、obs `0x0C440000`、chn `0x0C500000`。
- 访问时写 `EXT_READL/EXT_WRITEL` + `byte=0x70<<4` + `bc=3`（4 字节）；失败时回退到逐字节写并回读校验。
- 选择器必须保留 ABL 的 `x0..x3`（特别是 `x0` 的 FDT），OS4 路径不修改 DTB/initrd/cmdline。
- `NativeSelector.S` 中的 `_KernelStart` 在打包时被脚本改写成跳转到 stock 内核原入口；`b.ne _CopyUEFI` 路径会跳到追加的 macOS 链。
- 选择器 bin 是 368 B；用 `repro/build-selector.sh` 的 clang/llvm-objcopy 流程汇编，哈希应与归档的 `NativeSelector.bin` 一致（`bbda201e…`）。
- 早期 HyperOS 路线里 `HyperOsReset.c` 还会清 SDAM0 reboot reason、SDI/TCSR；**最终验证版不使用这些额外步骤**，只写 SDAM2 magic 后用固件标准冷复位。不要把两条路线混在一起。

---

## 2. 当天遇到的问题与根因

### 2.1 旧 kShimC 双层菜单 / 启动慢

- 现象：原本是 kShimC 外层菜单 → macOS 仍进入 UniXNU 内层菜单（1 秒/0 秒等）；外层 UI 的卡片过渡、菜单文字、字体和计时也有问题。
- 已完成：只替换 kShimC 4 MiB `Attached Shim` 中的主菜单渲染器（`outer-menu/source-overlay/`），保留原有选择索引、按键、分发和载荷；最终 `f155bbb8…` 在临时启动下进入 macOS 和 OS4，macOS 内层倒计时为 0。
- 4 MiB 链接槽溢出：缩小纹理/绘制缓冲（`CONFIG_KSHIM_LVGL_BUFFER_BYTES=97536`，8 行/块）后，链接余量约 85,696 B；`lv_group_add_obj` 对 UI 辅助项做了边界保护。
- 为什么没有作为最终方案：仍有两层菜单，macOS 路径从确认到内核界面约 32 秒；bf25 单镜像链约 5 秒进桌面。最终改用 bf25 + NativeSelector 的单镜像路径；`outer-menu/` 作为可复用的 kShimC 菜单替换参考保留。

### 2.2 UEFI 直接加载原厂 HyperOS：`Access Denied (0xF)`

- 现象：中文卡片菜单选澎湃 OS，屏幕显示 `HyperOS / LoadImage / Access Denied (0xF)`；诊断版读到 `SB1 SM0 DB3041 A0`（SecureBoot=1、SetupMode=0、db 3041 字节、Action 未分类）。
- 证据：原厂内核 PE 证书表为空；实际 db 的两条 X.509 为 Microsoft Windows Production PCA 2011 和 Windows UEFI CA 2023（指纹 `E8E9…1961`、`076F…E330`）；PK/KEK 则为 Project Silicium 及 Microsoft KEK。
- 结论：**不是菜单配置问题，是 Secure Boot 在 `LoadImage` 阶段拒绝了未嵌入受信签名的 EFI 镜像**。在不修改信任库/没有受信签名材料的前提下，继续修菜单无效。
- 辅助证据：`dsh-nosb` 通过 `UNIXNU_FIRMWARE_DEFINES=ENABLE_SECUREBOOT=0` 关闭该固件的 `DxeImageVerificationLib` 后，`LoadImage` 通过；随后出现新问题（见 2.3）。这只用于定位，不是最终方案。

### 2.3 关闭 Secure Boot 后停在 `StartImage`

- `dsh-trace`/`dsh-stage` 把阶段写到屏幕，最终图像显示 `BOOT: StartImage`：`LoadImage` 已通过，`StartImage` 未返回（或返回前无后续输出）。
- `dsh-silent` 把 `gST->ConOut`/`StdErr` 的 `OutputString` 替换为空实现后，实机仍停在 `StartImage`。
- 当时推断的“ConOut 输出路径是阻断点”**没有得到证明**；EFI stub 的 FDT/initrd/cmdline 等价性、内核早期控制台等仍有多项未验证。
- 结论：这条路线停止。不要把它当作“再试几个 ConOut 变体就能过”的确定性任务；除非有新证据（内核早期调试、EFI stub 入口日志等）。最终方案完全绕开 UEFI 启动 Android。

### 2.4 早期 PMIC magic + 664 B BootShim 方案：小米 Logo 反复重启

- `hyperos/ezhy-011-dualboot-offline.img`（142,708,736 B，SHA-256 `9a3e5aa3…`，构建自 dsh-nosb FAT + `BootShim.Dualboot.bin` + `HyperOsReset.efi`）按授权刷入 `boot_a` 后：开机停在小米 Logo，反复重启，未见菜单、无早期日志；根因未定位。
- 测试过程中，多次 `fastboot boot` 又出现 `Load Error`（连已知可启动的 dsh-stage 92 MB 也报），`getvar` 显示 `slot-retry-count:a=0`、`slot-unbootable:a=no`；执行 `fastboot set_active a` 后 retry-count 恢复为 7（当轮授权）。
- 结论：**不要复刷 `9a3e5aa3…`**；它和最终验证的 368 B `NativeSelector` 不是同一个设计。最终方案是把 stock OS4 kernel 保留在原始入口并把 `NativeSelector` 放在它前面（见第 1 节），经独立打包和真机持久验证。

### 2.5 `fastboot boot` 与“持久启动”的区别

- `fastboot boot` 只临时加载镜像；冷复位后运行的是当前已刷写的 `boot_a`。因此“选 OS4 → 冷复位 → 选择器命中”的闭环，**必须把候选写入 `boot_a` 并重启才能验证**；只用 `fastboot boot` 会把结果归属到旧的已刷镜像。
- 相反，macOS 单次启动/菜单画面可以通过 `fastboot boot` 临时看，但写入测试必须逐次取得用户明确授权。
- **验证陷阱**：不要只凭 SSH 不可达就判定启动失败。系统可能已进入图形界面但网络/sshd 尚未就绪；应先看屏幕、USB/Fastboot/ADB 状态，再决定是否回退。本日曾因此过早回退并打断一次已经进界面的测试（记录见项目 `docs/HANDOFF.md`）。自动回退/重启必须慎重。

### 2.6 打包器本身的坑

- `pack.py` 对输出文件用 `open("xb")`，已存在同名镜像会直接失败；重跑前移动/删除旧输出。
- `pack.py` 的工程路径默认写死：`/root/sheng/ezhy-010`、`/mnt/c/SGL/kshimc-build/os4-stock-boot.img`；换机器要改路径。
- 选择器初始版本有一个“objcopy 前未链接导致 ADR 未重定位”的失败候选（`failed-unlinked-selector.verification.json`）；归档中的可用 `.bin` 可用 `repro/build-selector.sh` 复现，且 `check-selector.py` 用 Unicorn 对两条分支做仿真校验（需另装 `unicorn`）。
- `unixnu.toml` 在 FAT 内用等长替换，新增内容必须不超过原长度（或用尾部空格补足）；否则 FAT 大小/布局断言失败。
- 打包脚本有硬断言：stock 内核在 selector 之后的字节保持一致、xnu 条目和 DTB 保留、总大小不超过 176 MiB 预算。不要因为改了 UI/壁纸而删掉这些断言。

### 2.7 UI 小坑（macOS 优先 / 樱花变体）

- 菜单中文标签必须使用 `SharkyBootMenuFont.h` 里实际包含的字形；自定义文案前先确认字形存在，否则屏幕出现缺字/方框。必要时重新生成字体图集，不要只改 `Cards.h` 字符串。
- 菜单卡片版的焦点刷新/倒计时重画曾出现“旧卡片残留”；外层菜单已用局部重绘解决，单镜像卡片版主要按秒重画整卡。改装时先保留已有渲染路径，再做小步界面改动。
- `macos-first` 只改顺序/标签/默认项；`cherry-blossom` 在此基础上改背景，重点检查 `BootWallpaper*.h` 是否被替换进 FAT/FD 构建；这些变体的差异都未改变 stock 内核正文。

---

## 3. 可复制的最小轮子

如果只想复用真正的“关键技巧”，优先看下面这些文件：

| 目标 | 直接复用的文件 |
| --- | --- |
| UEFI 菜单增加原生 OS4 动作 | `bf25-native-os4/NativeHyperOs.h`、`repro/patches/UniXNU-bf25-native-os4.patch` 中 `Boot.c/Config.c/Internal.h` 的改动（或同目录 `native-action.patch`） |
| 一次性选择器 | `bf25-native-os4/NativeSelector.S`、`repro/build-selector.sh`、归档的 `NativeSelector.bin` |
| 把选择器和 macOS 链塞进 stock boot image | `bf25-native-os4/pack.py`、`hyperos/patch_dualboot.py`、`outer-menu/source/packer/*.py` |
| 完整从基线源码到已验证状态 | `repro/patches/UniXNU-bf25-native-os4.patch` + `repro/patches/uefi-sheng-memorymap.patch` |
| macOS 优先/樱花 UI | `repro/patches/UniXNU-macos-first.patch` 或 `UniXNU-cherry-blossom.patch`，对应 `macos-first/`、`cherry-blossom/` 脚本 |
| kShimC 外层菜单替换（另一条路线） | `outer-menu/source-overlay/`、`outer-menu/source-tracked.patch`、`outer-menu/README.md` |
| 问题复现/诊断工具 | `cards/`（健康诊断分支）、`dsh-nosb/`、`dsh-trace/`、`dsh-stage/`、`dsh-silent/`、`cards/early/`、`cards/db/`、`cards/pk-kek/` |
| 上游先例与调用链 | `GITHUB_RESEARCH_20261222.md`、`hyperos/` |

**最短拼装路径**（详细的命令和输入哈希见 [`REPRODUCE.md`](REPRODUCE.md)）：

1. 以 `UniXNU 733ec93…`、`UniXNU-sheng 358df51…`、`uefi-sheng f8cd578…` 的 EZHY-010 可构建树为起点；
2. 应用 `repro/patches/UniXNU-bf25-native-os4.patch` 和 `repro/patches/uefi-sheng-memorymap.patch`；
3. 构建 UEFI firmware 得到 `SILICIUM_UEFI.fd`；
4. 汇编 `NativeSelector.S` 得到 `NativeSelector.bin`；
5. 准备两份**未入库**基线：bf25 中文卡片镜像（SHA-256 `bf25d70f…`）和原厂 OS4 `boot.img`（SHA-256 `e6aa3b8f…`）；
6. 运行 `bf25-native-os4/pack.py` 生成最终镜像；核对 SHA-256 与校验 JSON；
7. 经授权只刷 `boot_a`，冷复位分别验证 OS4 和 macOS。

**移植到别的机型/别的 UniXNU 菜单时必须改的**：SPMI PPID/cell/magic（如果不是 SM8550+PMK8550）、SPMI/PMIC 寄存器地址、FD_BASE/FD_SIZE、boot 分区大小/预算、stock 内核入口偏移、`unixnu.toml` 条目 id/顺序、UI 分辨率与字形、选择器汇编入口。不要直接把这套地址换到不同 SoC 上。

---

## 4. 当前验证状态（不要误读为全部通过）

| 项目 | 状态 | 证据/边界 |
| --- | --- | --- |
| `bf25-native-os4` 109.6 MiB 单镜像 | **真机持久验证**（用户反馈） | 写入 `boot_a` 后：选一次 OS4 → 重启直达 OS4、无第二次菜单；普通重启选 macOS 约 5 秒进桌面 |
| `macos-first` | 离线构建通过，未上机 | 哈希 `bf02256b…`；菜单顺序 macOS 优先、默认 xnu、15 秒 |
| `cherry-blossom` | 曾是 `boot_a`（芯片修复前基底）；SSH 见 macOS 上线；**屏幕表现待用户确认** | 哈希 `9c2d5913…`；23:34 刷写、重启、23:34:58 SSH 验证 macOS 27.3；当前是芯片名修复版的回退基线 |
| `cherry-blossom-chipname`（当前 `boot_a`） | 已真机验证芯片名显示；菜单视觉待确认 | 哈希 `5e765479…`；基于 `9c2d5913…`，仅 ADT `/product` 增加 `product-soc-name = "Qualcomm Snapdragon 8 Gen 2"`；2026-12-23 00:47 用户授权刷 `boot_a`，SSH 确认 `Chip: Qualcomm Snapdragon 8 Gen 2` 与 `ioreg` 属性 |
| 本轮归档复核 | 通过（见 `REPRODUCE.md` 第 8 节） | 源码补丁 `git apply --check`、选择器汇编与归档 `.bin` 一致、三份镜像用归档 pack 脚本重新构建得到原 SHA-256、`build-chipname.py` 重跑得到原 `5e765479…` 镜像（本轮没有再次刷机） |
| 真机长期稳定性、反复切换、供电/温度 | 未验收 | 不在本日启动器归档的已完成范围内 |

## 5. 参考与许可证

- 上游方案与参考：kShimC（GPL-3.0）、SharkyWoA/UEFI-sheng（Sharky 菜单头文件 MIT）、UniXNU/UniXNU-sheng/uefi-sheng。
- 详见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 和 `outer-menu/source/LICENSE`。
- 本归档整理的是用户设备上的适配与验证记录；不代表上游已合并，也不代表在其他设备上无需验证即可使用。
