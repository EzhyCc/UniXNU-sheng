# EZHY-002：16 GB 内存窗口与 outside memory 离线分析

- 负责人：DSH
- 日期：2026-12-14
- 状态：DEVICE_TEST（2026-12-15 两轮真机写入均成功；容量已达 15.22 GiB，正常重启/压力/长期稳定性待验收）。证据目录：[candidate14](./candidate14/README.md)、[candidate14-high](./candidate14-high/README.md)、[device-test](./device-test-20261215/FLASH_LOG.md)。
- 实机输入：`work/P1/dsh-device-readonly-20261214.txt`（用户从平板 macOS 粘贴的只读结果）
- 设备基线：`UniXNU` `77b6ba9` / `device-hm` `25d8b33`
- 本轮源码工作树：`/root/sheng/dsh-worktrees/EZHY-002-memory14`（分支 `dsh/EZHY-002-memory14`，基于 `77b6ba9`，未提交）

> **修正（2026-12-14）：** 本报告最初只分析了当前 `vendor_boot` / DarwinBoot 9 GiB managed-window 链，并建议 13 GiB 候选。用户随后指出 `meqinxi-hub/mi6spro` 的 16 GB + 1 TB 方案，并要求以现有实现为主、借鉴其方法。重新核对后，13 GiB 候选撤回；当前建议保留我们的 managed-window/源码路线，以 14 GiB 全 bank window 作为下一离线候选，详见“融合落点”。mi6spro 的二进制 UEFI 补丁只用于其旧 loader，不直接套到我们的源码构建。

## 2026-12-15 真机结果（先看这里）

- 在用户授权下先写入 `candidate14` 的 boot loader 与 14 GiB vendor_boot，设备进入 macOS 桌面，但内存只显示 **11.22 GiB**。实测 `hw.memsize=12,049,956,864` B；`window 0x880000400+0x380000000 usable 0x27a4fc000`。14 GiB window 已生效，缺口在 window 内的排除区（4.088882 GiB）。
- `ioreg` 确认 `darwinboot-memory-size=0x380000000`、`floor=0x880000000`。根因定位到 `uefi-sheng/.../MemoryMapLib/MemoryMapLib.c` 把 16 GB bank 的动态补全上界截在 `0xb00000000`（12 GiB 机型顶部），丢掉高 4 GiB。
- 在隔离 worktree `dsh/EZHY-002-highbank` 把该上界改为 `0xc00000000`，重建 loader，仅再写 boot_a。真机启动后“关于本机”显示 **15.22 GB**；`hw.memsize=16,344,924,160` B（15.222397 GiB），`kern.boot_payload_memory` 为 `window 0x880000400+0x380000000 usable 0x37a4fc000`。usable 和 hw.memsize 相对上一轮都精确增加 4 GiB。证据：`device-test-20261215/FLASH_LOG.md`、`boot-success-about-15.22GB.png`。
- 当前结论：**容量识别已通过真机验证**（10.36 GiB → 11.22 GiB → 15.22 GiB）；正常重启、高内存压力、显示/触控/GPU/音频/Wi-Fi/温控及长期稳定性尚未验收，不能标为最终完成。

## 2026-12-14 离线候选完成

已按用户指示先把 14 GiB managed-window 路线做成独立离线候选，未触碰平板。候选标识 **EZHY-002-MEM14-OFFLINE-01**，完整文件与校验见 [candidate14/manifest.json](./candidate14/manifest.json)。

- 隔离工作树中把 `DarwinWindowSizeValid` 上限从 `0x240000000` 提到 `0x400000000`，ADT 生成器上限同步提到 16 GiB；`native-4k-bootstrap-capacity.patch` 的 22 页改为 48 页，并同步调整 host 边界测试。
- 成功重建 `SILICIUM_UEFI.fd`：3,145,728 B，SHA256 `3eee01f2be594d62fbb978c58c897b1a2f62d2e954c5c466f3fb0b8942264117`。重建后的 DarwinBoot PE 的范围判断使用 `0x400000001`/`0x3f0000001`，即上界 `0x400000000`（16 GiB）；原 FD 的上界是 9 GiB。反汇编见 [loader-bound-disassembly.txt](./candidate14/loader-bound-disassembly.txt)。
- 生成 14 GiB ADT：`darwinboot-memory-size=0x380000000`，`darwinboot-memory-floor=0x880000000`，保留 64 个 excluded 槽、16 个 outside 槽和 P0-07 实际保守的 `outside-kept`（`0xd0000000:0x10000`、`0x800000000:0x300000000`）。ADT SHA256 `0491089dcd0e0ff7dd485340c702e234b350b798301d7e095754579aa88d67c8`。
- 复用 P1 已构建并已绑定 P0-07 Data seed 的 48 页内核，未重新编译内核：SHA256 `d2de0593f37be7922ebeed0e1db388e9d00612213ed4d1ee2b4fa4f4f0f1a8b6`；独立检查为 48 个 bootstrap 页、80 个 fileset 项，kernel HMAC 与 sidecar 匹配。
- 产出成对的离线镜像：
  - 无 ramdisk、用于 `boot_a` 的 UEFI loader：`boot-loader-v4.img`，1,191,936 B，SHA256 `aebcd95eee7f6f9e1029aefe36b05582bfde5014df9055ec28eb2cb0e31598c3`。
  - 14 GiB payload：`vendor_boot-14G-39612E4C.img`，100,663,296 B，SHA256 `41714c0af51700cce5390fe1766dcc3a206258591924264a485faff4f5efa567`。
- 静态核验通过：vendor_boot 容器重打包与回读、FAT 往返、TOML 菜单、无 `data-reset`、P0-07 的 seed/vroot/gpuaddon/trustcache 保持、ADT 两项内存属性、48 页内核 HMAC、boot v4 的空 ramdisk 与内嵌 FD/loader 哈希。
- 仅完成离线构建和静态校验。尚未验证真实固件内存图、14 GiB 窗口的实际分配、bank1 稳定性、48 页 page table 的真实启动，以及显示/触控/GPU/音频/Wi-Fi/正常重启。任何 `fastboot boot/flash` 仍需当轮明确授权。

## 已复核的数据

| 项目 | 观测值 |
|---|---|
| `hw.memsize` | 11,128,602,624 B = **10.364319 GiB** |
| managed window | `0x8c0004000 + 0x240000000` = **9.000 GiB**，usable 同为 9 GiB |
| window 末端 | `0xb00004000` |
| `darwinboot-memory-size` / floor | 9 GiB / `0x8c0000000` |
| `darwinboot-memory-outside` | 16 项，合计 **6.275391 GiB** |
| `darwinboot-memory-outside-kept` | `0xd0000000+0x10000`、`0x800000000+0x300000000` |
| 当前可见内存 - window | **1.364319 GiB** |

`darwinboot-memory-outside` 区间分类（逐项见 [analysis-output.txt](./analysis-output.txt)）：

- 低 32 位空闲区间 13 项：**1.364319 GiB**。
- 位于 floor 以下的高地址 bank 区间 2 项：**0.911133 GiB**，全部落在当前静态 `outside-kept` 保留范围内。
- 位于当前 window 以上的高区间 1 项：`0xb00010000..0xbffff0000`，**3.999939 GiB**。

## 内存模型结论

1. 当前 `hw.memsize - 9 GiB window` 正好等于低 32 位 outside 区间合计（1.364319 GiB）。这与现有 XNU outside adoption 记录完全吻合，说明当前额外可见内存来自低 bank 的 outside adoption。
2. 高地址 bank 的 0.911133 GiB 被 `outside-kept` 保留。当前源码注释记录了采用该 bank 曾出现冻结或闪烁，因此下一候选不应把这些区间当作普通可用内存直接放开。
3. 高区间 `0xb00010000..0xbffff0000` 的 3.999939 GiB 在当前 window 之上。当前 `window-outside-memory-adoption.patch` 只考虑位于 managed span 以下的 outside 区间；这颗高区间位于 span 以上，因此不会进入本次 outside adoption。要使用它，必须扩大 managed window。
4. 9 GiB window 加全部 6.275391 GiB outside 表项为 **15.275391 GiB**；相对当前可见内存的 4.911072 GiB 差值正好由“高区间 3.999939 GiB + 被保留的 bank1 0.911133 GiB”构成。这里 15.275391 GiB 是表项上限，不代表全部可安全映射。

## mi6spro 方案（参考与可借鉴部分）

已核对 `meqinxi-hub/mi6spro` 的最新 main（`0647e291`），包括 `README.md`、`docs/BUILD_GUIDE.md`、`docs/FLASH_AND_RECOVERY.md`、`patches/UniXNU/0001-xnu-16gb-bootstrap-capacity.patch`、`scripts/patch_uefi_16gb.py`、`patches/ShengUfs/0001-rootlayout-use-macos-partition.patch`、`configs/unixnu.toml`，以及 kShimC 的 `memory_overlay.c`。该仓库的核心方案不是继续调整当前 DarwinBoot window。

### 16 GB 内存

1. XNU 的 `native-4k-bootstrap-capacity.patch` 将 `BOOTSTRAP_TABLE_SIZE` 从 `ARM_PGBYTES * 22` 改为 `* 48`。
2. kShimC 的 `memory_overlay.c` 重建 `/memory` 时只保留 `reg`，不带 `ddr_size`。
3. 用 `scripts/patch_uefi_16gb.py` 修补 `sheng-uefi`：默认偏移 `0x2650`，将指令 `0xB4FF6F40`（`cbz x0, bailout`）改为 `0x1400000F`，跳过缺失 `ddr_size` 导致的回退。
4. 该路线使用 `kShimC` 的 `boot_a`/`boot_b` 双系统引导链；仓库声明 16 GB 机型可得到约 15.03 GB 可用内存。它不依赖当前 `vendor_boot` P0-07 / DarwinBoot 的 9 GiB + outside adoption 路径。
5. 该二进制补丁面向需要修复缺失 `ddr_size` 回退的旧 `sheng-uefi`。我们当前 `uefi-sheng/Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c` 已在源码层处理 `DdrSize==0`、多 memory 节点和 8/12/16 GiB 布局，因此不直接套用这个按固定偏移打补丁的脚本。当前构建的 SILICIUM_UEFI.fd 在 0x2650 处也并非脚本期望的 `0xB4FF6F40`。

### 1 TB 存储

- 该路线面向已存在 GPT 分区 `macos` 的设备：ShengUfs 的 `rootlayout` 补丁把根布局查找名称从 `userdata` 改为 `macos`，Data 卷目标为约 455 GiB。
- 仓库文件清单和全文搜索未发现创建/缩小分区的 `sgdisk`、`parted` 等脚本，也没有完整的 455 GiB seed 生成步骤。它提供的是启动、根布局和系统侧补丁；512 GB `macos` 分区是前置条件。
- 当前平板的 Fastboot 只返回 `userdata` 约 971.42 GiB（`0xf2dabbb000`），`partition-type/size:macos` 均不存在；当前可见的 Data 仍是约 210 GiB。因此 1 TB 尚未就绪，后续必须另做完整的备份、userdata 缩小和 `macos` 分区/seed 计划，不应因应用了 ShengUfs 补丁就视为已完成。

## 融合落点：以我们的 managed-window 实现为主

- 我们的当前 `uefi-sheng` 源码已经支持缺少 `ddr_size` 时继续使用已验证的 memory bank，也会收集多个 memory 节点；因此不需要照搬 mi6spro 的 `0x2650` 二进制补丁。
- 当前实机只看到 10.36 GiB 的原因在更下层：ADT 的 `darwinboot-memory-size` 仍为 9 GiB，DarwinBoot 只给出 9 GiB managed window，XNU 再通过 outside adoption 加入低 bank 的 1.364319 GiB。高地址 bank（0.911133 GiB）和高区间（3.999939 GiB）都没有进入主 window。
- 本轮候选已把 window 改成 **14 GiB**，并把 floor 下移到 `0x880000000`：`0x880000000..0xc00000000` 覆盖 bank1 剩余部分、当前 9 GiB window 和 4 GiB 高区间；低 bank 继续由现有 outside adoption 加入。
- 已配套 `WindowSize.h` 的 16 GiB 上限、生成器的 16 GiB 上限和 48 页 bootstrap（`work/P1/memory16-capacity.patch` 中的规则），并重新生成 ADT 与 UEFI loader。48 页内核复用 P1 已构建并绑定 P0-07 seed 的产物，本轮未重编内核。候选已通过离线构建/静态校验，真实分配与稳定性仍待验证。
- 按已知区间粗算，14 GiB 主 window 内有约 13.911072 GiB 空闲，加上低 bank outside 1.364319 GiB，合计约 **15.275391 GiB** 已知空闲上限；实际可见值应接近 mi6spro 的约 15.03 GB，但仍要由构建和设备日志确认。
- 风险：先前源码记录过通过 outside adoption 加入 bank1 时冻结/闪烁；把这些 bank 放进主 window 是否出现同样问题尚未验证。若 14 GiB 主 window 的稳定性证据不足，回退到“保留我们的内核/PR183，只为启动内存 handoff 引入 kShimC + sheng-uefi 路径”的适配方案。
- PR #183 派生镜像继续先处理 `gpu-bundle-system=1` 回归（见 `docs/DECISIONS.md`）。1 TB 侧先只做备份与分区方案评估；在用户对设备分区操作的明确指令前不执行写入。

## 旧分析：当前链的 13 GiB 窗口假设（已撤回）

> 本节为收到 mi6spro 项目地址前的分析。13 GiB 候选不再作为路线或任务；保留它仅用于解释当前 `vendor_boot` 链为什么只有 10.36 GiB。

目标不是直接把参数写到 16 GiB，而是先争取把已知的高区间纳入 managed window，同时保留现有稳定基线：

```toml
# 仅作候选设计，不应用于当前镜像
"owned_memory_size" = "0x340000000"       # 13 GiB
"owned_memory_excluded_ranges" = 64
"owned_memory_floor" = "0x8C0000000"
"owned_memory_outside_ranges" = 16
"owned_memory_outside_reserved" = [
  "0xd0000000:0x10000",
  "0x800000000:0x300000000",
]
```

- 13 GiB window 从 `0x8c0000000` 到 `0xc00000000`，可以覆盖当前高区间；实际 window 起点、排除区由 loader 根据固件内存图决定，须看启动日志确认。
- 若高区间可用且排除项符合预期，理论内存上限为 **14.364258 GiB**（当前 9 GiB + 高区间 3.999939 GiB + 低 bank 1.364319 GiB）。这仍低于包含被保留 bank1 的 15.275391 GiB。
- 目标 16 GB 若要接近 15 GiB，需要评估被保留的 bank1；先把高区间跑稳，比一次放开全部内存更可控。

### 旧方案的配套改动（已撤回）

1. **Loader**：`DarwinBoot` 的 `WindowSize.h` 当前只接受最大 9 GiB；须应用 16 GiB 容量上限并重建提供 window 选择的 loader。仅重打 `vendor_boot` payload 中的内核/ADT 不够。
2. **ADT 生成器**：`scripts/unixnu/devicetree.py` 当前上限为 9 GiB；须应用 `memory16-capacity.patch` 的 16 GiB 上限规则，使 `owned_memory_size=0x340000000` 能通过生成器校验。
3. **内核**：须使用/重建带 48 页 bootstrap page-table 容量的内核。当前本地 `77b6ba9` 的 `native-4k-bootstrap-capacity.patch` 仍是 22 页；官方 main 为 16 页。P1-01 内核的 48 页结果来自之前的单独构建，并非当前工作树可自动复现。
4. **PR #183 路线**：PR #183 基于官方 main，已带 #366 strip-debug 的官方内容，但不自动带有本地 P1 的 48 页、loader 16 GiB 上限和生成器 16 GiB 上限。下一候选应在这条路线上明确核对这些本地内存改动。
5. **范围**：保留当前运行时的保守 `outside-kept` 两区间；不要先缩窄 bank1 保留区以满足“看起来更大”的数字。

### 当前链分析的风险与未验证项

- 高 4 GiB 区间只在当前输出中表现为 firmware 空闲区间，尚未被 XNU 放进 managed window，也没有实际探测过归属或稳定性。
- XNU 在 managed window 内不会像 outside adoption 那样逐页做探针；若固件把其他所有者内存标成可用，直接纳入 window 的风险高于当前低 bank adoption。必须先有独立候选、启动日志与压力测试。
- 当前输出没有完整的 UEFI 内存图；扩大 window 后的 excluded ranges 数量、位置和 64 槽容量必须由实际 loader 结果确认。
- 13 GiB 是否可由 48 页 bootstrap page tables 稳定映射，静态容量前提之外仍需构建和实机验证。
- 当前源码 `board.toml` 的第二个保留区间写的是 `0x880000000:0x280000000`，运行时输出是 `0x800000000:0x300000000`；两者都在保留 bank1，但范围不同。本轮 ADT 明确复现运行时使用的保守范围并在候选里保留；`board-memory14.patch` 同时把后续源码生成配置对齐到该范围，但尚未应用到共享 `device-hm`。
- PR #371 的多 memory bank ADT 支持当前仍是未合入参考项；当前 `sheng.dts` 只有一个 `memory@80000000` 内存节点，本轮 window 候选不依赖它。若后续 DTS 改为多 bank 描述，再评估合入。

### 旧方案的最小验证顺序（已撤回）

1. 先取运行中的 `vm.pagesize`、`vm.pages`、`vm.pages_excluded` 与启动参数，保存到只读证据。
2. 离线构建只改变 loader 上限的测试包，ADT 仍保持 9 GiB，确认启动与现有功能无回归。
3. 构建独立命名的 13 GiB window 候选：核对 ADT 更新、loader 15/16 GiB 上限、48 页内核、现有 Data seed、VUUID、HMAC 与参数全部一致，且不带 `data-reset`。
4. 在取得当轮设备操作授权后，先临时启动/回退路径验证；检查 `kern.boot_payload_memory`、`hw.memsize`、`vm.pages`、`vm.pages_excluded`、正常重启和 Data 保持。
5. 做内存压力、应用启动、GPU、音频、Wi-Fi、温控和重启回归；任何冻结/闪烁先回退到 P0-07 基线并记录，不继续加内存。
6. 保留 P0-07、原 Data、原有启动镜像和各自 SHA256；每个候选使用独立名称与回退说明。

## 证据与脚本

- 输入证据：`work/P1/dsh-device-readonly-20261214.txt`
- 解码脚本：[analyze_memory.py](./analyze_memory.py)
- 输出：[analysis-output.txt](./analysis-output.txt)
- 关键源码：`/root/sheng/UniXNU/profiles/os/macos-27.3-26C5035r/patches/xnu-12377/window-outside-memory-adoption.patch`、`window-memory-excluded-ranges.patch`、`drivers/DarwinBoot/DarwinBootPkg/Driver/MemoryWindow.h`、`WindowSize.h`、`scripts/unixnu/devicetree.py`、`device-hm/board.toml`、`device-hm/dts/sheng.dts`
- 相关上游参考：UniXNU PR #371（多 memory bank ADT；未合入）

本报告是离线设计分析，不是候选镜像、编译通过或实机验证结论。
