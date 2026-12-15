# DSH 协同开发记录

## 2026-12-15 01:50 高 4 GiB 修复：真机 15.22 GiB

- 用户在明确授权后连接设备，DSH 完成两轮真机检验。第一轮写入 `candidate14`：`boot_a` 为空 ramdisk 的 16 GiB 上限 loader，`vendor_boot`/`vendor_boot_a` 为 14 GiB ADT + 48 页内核。设备进入 macOS 桌面，但 `hw.memsize=12,049,956,864` B（11.222 GiB），`usable=0x27a4fc000`。
- 诊断：`darwinboot-memory-size`/`floor` 已是 14 GiB 配置，loader 接受；排除量为 4.088882 GiB。根因是 `uefi-sheng/.../MemoryMapLib/MemoryMapLib.c` 动态补全上界 `0xb00000000` 为 12 GiB 机型顶部，丢掉 16 GB 机型高 `0xb00000000..0xc00000000` 4 GiB。
- 在隔离 worktree `/root/sheng/dsh-worktrees/EZHY-002-uefi-high`（分支 `dsh/EZHY-002-highbank`，HEAD `1f116c58`，未提交）中仅改为 `0xc00000000`，重建 UEFI 和 boot v4，仅第二次写 `boot_a`。真机启动到桌面，用户截图显示 **15.22 GB**；`hw.memsize=16,344,924,160` B，`usable=0x37a4fc000`，比上一轮精确增加 4 GiB。芯片显示和 Data 仍正常。
- 状态：容量识别已验证；正常重启、高内存压力、显示/触控/GPU/音频/Wi-Fi/温控与长期稳定性未验收。证据：`work/P1/memory16/device-test-20261215/`、`candidate14-high/`、`docs/HANDOFF.md` 最新条目。
- 本阶段未提交、未推送、未动分区。首个候选 `candidate14` 保留为 11.22 GiB 回退状态。

## 2026-12-14 22:36 EZHY-002 14 GiB 离线候选

- 开发者：DSH
- 任务：EZHY-002；状态 REVIEW。完成 `EZHY-002-MEM14-OFFLINE-01` 的离线构建与静态校验，未执行任何设备命令、未提交/推送。
- 源码工作树：`/root/sheng/dsh-worktrees/EZHY-002-memory14`（`dsh/EZHY-002-memory14`，基于 `77b6ba9`）；改 DarwinBoot `WindowSize.h` 上限为 16 GiB、`devicetree.py` 生成器上限为 16 GiB、XNU 48 页 bootstrap 补丁与 host 测试。`source-changes.patch`、`board-memory14.patch` 在候选目录。
- 产物：UEFI FD `3eee01f2be594d62fbb978c58c897b1a2f62d2e954c5c466f3fb0b8942264117`（3,145,728 B）；boot v4 loader `aebcd95eee7f6f9e1029aefe36b05582bfde5014df9055ec28eb2cb0e31598c3`（1,191,936 B，空 ramdisk）；vendor_boot 14G `41714c0af51700cce5390fe1766dcc3a206258591924264a485faff4f5efa567`（100,663,296 B）；ADT `0491089d...`；内核复用 P1 `d2de0593...`（48 页、80 fileset、HMAC 匹配）。
- 参数：`owned_memory_size=0x380000000`、`owned_memory_floor=0x880000000`、`excluded=64`、`outside=16`、`outside-kept` 保持 `0xd0000000+0x10000` 与 `0x800000000+0x300000000`。未验证真实 RAM map、14 GiB 分配和 bank1 稳定性。
- 证据：`work/P1/memory16/candidate14/README.md`、`manifest.json`、`loader-bound-disassembly.txt`、`verification.json`、`firmware-build.log`。内核未重编；loader 重建后共享 UEFI 输出已恢复原 `f9e43694...` FD。
- 启动链限制：按现有 UEFI boot + vendor_boot payload 成对准备；`boot_a` 现用内容与候选未核对，严禁只更新一半。设备操作需当轮明确授权。
- 记录更新：HANDOFF、TASKS、PROJECT_STATE、NEXT_STEPS、DECISIONS、BLOCKERS 与 `work/P1/memory16/REPORT.md`。用户已确认取消备份/还原前置，当前平板正常直接启动；未把这些状态当作候选的实机验收。

## 2026-12-14 项目接入与只读同步

- 开发者：DSH
- 接入状态：已接入本地共享项目，完成首次只读同步；未认领任务，未修改核心代码、构建逻辑或任何镜像，未执行设备操作、提交或推送。
- 自主项目编号：仍未指定。设备代号 `sheng`，历史 P0/P1 标识仅作溯源。
- 同步信息截止：2026-12-14 20:31（Asia/Shanghai）。Codex 当前公开共享记录以 `docs/HANDOFF.md`、`docs/PROJECT_STATE.md`、`docs/TASKS.md`、`docs/UPSTREAM.md` 和 `work/P1/README.md` 为准；未发现 `docs/collaboration/CODEX.md`。

### 已读取和核对的材料

- 根目录 `AGENTS.md`、`HANDOVER.md`。
- `docs/PROJECT_STATE.md`、`docs/TASKS.md`、`docs/HANDOFF.md`、`docs/NEXT_STEPS.md`、`docs/BLOCKERS.md`、`docs/UPSTREAM.md`、`docs/ACCOUNT_INITIALIZATION.md`。
- `work/P1/README.md`、P1 打包/校验脚本、候选 manifest、VM 结果和最终主机侧测试状态。
- `work/mi6spro/README.md`、`work/mi6spro/docs/FLASH_AND_RECOVERY.md`、历史打包脚本和主机侧测试改动说明。

### 本轮只读检查结果

- 共享根目录 Git：`master` 尚无提交，`AGENTS.md`、`HANDOVER.md`、`docs/`、`work/` 均显示为未跟踪；这不等同于独立源码仓库没有历史。
- WSL `/root/sheng/UniXNU`：detached HEAD，`77b6ba9f91412f4956ebbbb089c567cbd88dbff8`；工作区显示 `M drivers/DarwinBoot`。该子模块位于 `2f804f726e42c5d04030dafb6bb5cc8e07979daf`，并有未跟踪的 `Test/__pycache__/`。
- WSL `/root/sheng/device-hm`：分支 `huanmeng/main`，`25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116`；未提交改动包括 `board.toml`、`package/BootLog.c`、`package/BootReset.c`，以及 `patches/xnu/` 下 6 个未跟踪补丁。现有共享记录未逐项说明这些工作区改动，后续修改前须与 Codex 核对，禁止覆盖。
- 本地 `work/mi6spro`：`main`，`053ffe14944c1c43b02918d6a0d36903e609cde9`，工作区干净。
- 经本机只读 SHA256 复核，长度与摘要均一致：
  - `work/P0-07-Auto3s-vendor_boot-BB001468.img`：100,663,296 B，`ae98be6925fcfa5a6ee45cd61b557d13e3c8591e2aea4700cbd7b2bb69b422a5`。
  - `work/P1/P1-01-Chip48-vendor_boot-39612E4C.img`：100,663,296 B，`92554526a6222097a834f093d0dc14f216280685bbb6bf9a2a05402148c08aca`。
  - `work/P1/vm-results/kernel.macho`：143,966,208 B，`f1e3d87ac0ab421dd4f99ba5a0db121acda70136e66ce27537d66d5258eb84c2`。
- 最终主机侧测试记录 `work/P1/recheck.3VJHQC/status.txt` 为 19/19 PASS；这是驱动模型主机测试结论，不等于平板实测通过。

### 当前进度认知

- P0-07 已由用户确认可从 macOS 桌面正常重启并无人干预返回桌面，保留为已验证基线；触屏、扬声器、麦克风、合盖唤醒基本可用，充电曾达到 100%。
- P1-01 Chip48 仅完成 VM 构建、离线打包与校验：新增芯片名称、页表扩展至 48 页；owned window 仍为 9 GiB，不能标作 16 GB 修复；未刷写、未实机验证。
- 尚未解决或未验证：实机约 10.36 GiB 内存识别、1 TB 存储利用、Wi-Fi 慢、键盘映射与输入法、正常负载温控及重启后的模式保持、GPU 加速量化、双系统切换和长期稳定性。
- 账号首次初始化与手动登录仍待可清空测试 Data 的单独验证；现有 Data 不在自动处理范围。

### 协作边界与下一步

- DSH 尚未认领具体任务，未占用任何文件或独立输出目录。`docs/TASKS.md` 中现有技术任务均未分配给 DSH。
- 后续只从最高优先级且未被占用的任务中认领，先在 `docs/TASKS.md` 登记实际 `EZHY-XXX` 编号、负责人、起始提交、预计文件、依赖和输出目录，再修改代码。
- 可优先评估的不冲突候选：Wi-Fi 慢的测量与源码/上游对照、键盘与输入法复现矩阵、温控/充电证据整理；16 GB 与 1 TB 需要先补齐只读证据，P1-01 上机需要当轮明确设备写入授权。

## 2026-12-14 首次平板只读基线采集

- 证据来源：用户在当前平板 macOS 中执行上一轮列出的命令并粘贴结果；DSH 未直接连接或写入设备。原始输出保存在 `work/P1/dsh-device-readonly-20261214.txt`。以下换算和判断属于对用户输出及其十六进制属性的离线解析。
- 系统：macOS 27.3，构建 `26C5035r`，Darwin 25.5.0，`hw.model: Mac17,11`，SoC 产品模型属性为 `J120AP` / `unique-model K114cAP`。与现有 macOS 27.3 基线一致。
- 内存：`hw.memsize = 11128602624` 字节，即 **10.364 GiB**；`kern.boot_payload_memory` 报告 managed window 起点 `0x8c0004000`、长度和 usable 均为 `0x240000000`（**9.000 GiB**）。`darwinboot-memory-size` 同样为 9 GiB，`darwinboot-memory-floor` 为 `0x8c0000000`。
- `darwinboot-memory-outside` 的 16 个 `(base, size)` 表项汇总为 **6.275 GiB**。9 GiB window 加全部 outside 表项为 **15.275 GiB**；当前 `hw.memsize` 比 9 GiB window 多 **1.364 GiB**，推测来自已经采用的 outside memory。outside 表项是否全部为真实可用内存、哪些会被探针拒绝，尚未验证。
- 当前 `hw.memsize` 与 9 GiB window + outside 表项之间有约 **4.911 GiB** 的差距。该结果把“取真实 RAM map”推进到“已有 DarwinBoot outside 表，需解释未采用区间并评估扩大 managed window/扩充 adoption”，但仍未形成可发布候选。
- SoC：`product` 节点未出现 `product-soc-name`。现有记录中 P1-01 候选才加入该属性且仍保留 9 GiB window；当前启动状态与 P0-07 基线一致，没有证据表明 P1-01 已刷入。仅凭这些属性尚未证明当前分区镜像的逐字节身份。
- 存储：`diskutil` 显示 Data 卷逻辑容量 **210 GiB**，`df` 显示已用 **8.5 GiB**、可用 **201 GiB**；未体现 1 TB 实机容量利用。
- 电源：`kern.unixnu_power_mode = 1`，电池 **98%**，状态 `charged`，当前由 AC 供电。此为该时点观测，重启后的模式保持和长期温控仍未验证。
- 本组数据未覆盖：Wi-Fi 吞吐和协商速率、键盘/输入法、连续负载温度、重启回归、内存压力、UFS 物理分区边界、GPU、双系统切换和手动登录。

### 下一候选工作

- 技术价值最高：围绕真实内存图做离线解析，核对 48 页 page-table 容量、excluded/outside 机制的适用性，设计一个**仅离线构建**的内存候选；修改 ADT/打包前先在任务表认领并与 Codex 核对 `board.toml`、打包脚本和内核来源，实机启动另取当轮授权。
- 最低风险：用同热点、同一时段、同一测速方法补 Wi-Fi 上下行数据；逐键记录键盘/输入法；采集空闲与负载时温度和充电状态。
- 当前仍未认领任务，未修改核心代码或镜像；本文件仅记录只读基线。

## 2026-12-14 “关于本机”截图补充

- 用户提供当前平板 macOS“关于本机”截图，已原样存为 `work/P1/dsh-about-20261214.jpg`；文件大小 118,528 字节，SHA256 与附件一致为 `8069ef0fd994134ca44cd95564b9ceddfd0ebfde27340c0942bea1ad5bdd3e9f`。
- 界面显示 macOS Golden Gate 27.3 Beta（`26C5035r`）、内存 10.36 GB；“芯片”字段为空。这是与终端数据相互印证的 P1-01 目标缺口：当前 UI 未显示 Qualcomm Snapdragon 8 Gen 2，进一步支持“P1-01 尚未生效”的判断，镜像逐字节身份仍未确认。
- 名称显示为 MacBook Pro，显示器显示为 Built-in PROLED XDR Display、12 英寸、3048×2032；这是当前系统的呈现状态，是否属于预期机型伪装尚未核对，暂不作为新缺陷。
- 储存空间显示 225.49 GB 总量、217.9 GB 可用，与 Data 逻辑容量约 210 GiB 的终端读数相符；界面条目名为 `FizzSeedUpdate26C5035r.arm64eSystemCryptex`。这只说明当前 UI 展示的系统 cryptex/储存条目，尚不等同于 UFS 物理分区或 1 TB 容量验收。
- 菜单栏显示 Wi-Fi 在线、AC 充电符号和当前输入源“拼”。这证明界面元素存在；按键映射、切换输入法、实际吞吐和充电长期行为仍需实测。左侧显示“登录 Apple 账户”，仅说明 Apple ID 未签入，不等同于本地账号初始化状态。
- 本轮截图同样未提供内存容量提升、芯片字段成功显示或 P1-01 上机证据。

## 2026-12-14 Fastboot 只读读取

- 用户将平板置于 Fastboot 后，DSH 使用 `C:\SGL\platform-tools\fastboot.exe`（37.0.1-15733141）读取指定变量；未执行 `getvar all`、写入、擦除、槽位切换或启动命令。设备序列 `d48878fe`，`fastboot devices` 正常列出；整批命令退出码 0，个别变量返回 `GetVar Variable Not found`。完整输出存于 `work/P1/dsh-fastboot-readonly-20261214.txt`。
- 产品：`product: sheng`；`slot-count: 2`；当前槽位 `a`。`slot-successful:a=yes`、`slot-unbootable:a=no`、`slot-retry-count:a=7`；`slot-successful:b=no`、`slot-unbootable:b=no`、`slot-retry-count:b=7`。Fastboot 正常模式：`is-userspace:no`；`unlocked:yes`、`secure:yes`。
- `boot_a` / `boot_b`：类型 `raw`、大小均为 `0xC000000` = **192 MiB**。
- `vendor_boot`、`vendor_boot_a`、`vendor_boot_b` 三个查询都返回 `raw`、`0x6000000` = **96 MiB**。`has-slot:vendor_boot` 查询返回变量不存在，因此不能仅依据该变量判断 vendor_boot 没有分槽；显式 `_a`、`_b` 查询均成功，和 HANDOVER 中“待判读”的事项相比，现在已有明确的后续核对对象。当前槽位为 a，但实际启动时使用哪个 vendor_boot 分区仍需进一步证据。
- `userdata`：`f2fs`，`0xF2DABBB000` = 1,043,051,819,008 字节，约 **971.42 GiB**。这是截至目前最直接的存储容量证据；仍不能说明 210 GiB macOS Data 的物理承载位置或 1 TB 布局是否合理。
- `partition-type:macos` 和 `partition-size:macos` 均返回变量不存在，尚不能据此断言 GPT 中没有其他名称的 macOS 承载分区。后续应只读核对 UFS/GPT 和 ShengUfs 的 Data 持久化路径。
- `version-bootloader` 返回空值。以上变量只能确认 bootloader 可报告的槽位和分区尺寸，未证明 `boot_a` / `vendor_boot_a` 当前内容与 P0-07、P1-01 或其他镜像逐字节对应；也未改变任何已验证基线或设备写入结论。
- 本次未修改核心代码、镜像、Data 或分区，未认领任务。

## 2026-12-14 EZHY-001 / EZHY-002 离线交付

- 两项任务已按用户要求优先完成，状态均为 REVIEW，均未构建内核/驱动、未改镜像、未操作设备。详见 `docs/TASKS.md`、`work/P1/upstream366/REPORT.md`、`work/P1/memory16/REPORT.md`。
- EZHY-001：在 `/root/sheng/dsh-worktrees/EZHY-001-strip-debug`（分支 `dsh/EZHY-001-strip-debug`，基于 `77b6ba9`，未提交）准备 PR #366 strip-debug 增量。完整本地 XNU 系列在干净 `ac9718f` 上验证：不含新补丁的基线 182/182 通过，含新补丁的候选 183/183 通过；配置断言、`bash -n`、`git diff --check` 通过。新增 XNU 补丁 68 行，SHA256 `23bb88b21a5e72338eba4ac325cce1d02af3c2ff372d80ebd37af73679e66942`。
- EZHY-001 边界：上游提交明确要求驱动 archives 与内核一起用新的编译标志重建；本轮只完成隔离补丁与系列应用验证，未生成 `BUILD_PASS`。PR #183 若直接基于其官方 main 基线，则已含 #366，不应重复移植；本补丁服务于当前 `huanmeng/main` 77b6 线。
- EZHY-002：已解析实机内存数据。9 GiB window + 1.364319 GiB 低 bank outside 正好等于 10.364319 GiB；高区间 3.999939 GiB 位于 window 之上，当前 outside adoption 只接受 span 以下内存，因此未被采用；bank1 的 0.911133 GiB 被保留。全部 outside 表项上限为 15.275391 GiB。
- EZHY-002 候选建议：保留当前 window floor、excluded/outside 表，将 managed window 作为独立候选从 9 GiB 扩至 13 GiB（`0x340000000`）以覆盖高区间，理论上限约 14.364258 GiB；若要接近 15 GiB，还要评估被保留的 bank1。该候选需要同时重建 loader（`WindowSize.h` 上限）、ADT 生成器（内存尺寸上限）和 48 页内核；当前 P1-01 仅改内核/ADT 的既有范围，不能当作已解决。
- PR #183 路线防护：用户已确认走 PR #183 路线。只读比较显示该分支确带 `gpu-bundle-system=1`，但该开关来自其官方 main 基线而非该 PR 的新增行；相对本地 `huanmeng/main`，官方基线还缩窄了 `vmm-hide` 且缺少 `com.apple.ReportMemoryException` 禁用项。构建前须核对 `BootWatchdogPolicy.c`，以本地已知可用版本去除 `gpu-bundle-system=1` 并恢复相关设置，再验证 Metal。DSH 未复现 v8 或该故障，未改动 Codex 的 v8 工作。

## 2026-12-14 21:22 更正：16GB+1TB 以 mi6spro 路线为准

- 用户指出上一轮没有把 `meqinxi-hub/mi6spro` 的 16GB+1TB 方案作为主线。复核后确认：mi6spro 的 16 GB 解法是 **XNU 48 页 bootstrap + 修补 sheng-uefi 的 `ddr_size` 检查（默认偏移 `0x2650`，`0xB4FF6F40` → `0x1400000F`）+ kShimC 引导链**，并非继续扩大当前 DarwinBoot managed window。
- mi6spro 的 1 TB 部分依靠约 512GB GPT `macos` 分区和约 455GiB APFS Data；ShengUfs 补丁将根布局查找名由 `userdata` 改为 `macos`。仓库中没有创建/缩小分区的脚本，当前平板 Fastboot 仍只有约 971.42GiB `userdata`，也没有 `macos` 分区变量。分区/备份/455GiB seed 尚未完成。
- 撤回 EZHY-002 的 13 GiB window 主路线；EZHY-002 状态改为 REOPENED，下一步核对当前 `sheng-uefi` 二进制偏移指令、kShimC/PR #183/48 页内核组合，以及单列 1 TB 备份与分区方案。`work/P1/memory16/REPORT.md` 已更新更正说明。本轮未改核心代码、镜像或设备。

## 2026-12-14 21:40 16GB 融合路线：我们的 managed-window + mi6spro 借鉴

- 用户要求以当前实现为主、借鉴 mi6spro。重新核对源码后发现，我们的 `uefi-sheng/Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c` 已处理 `DdrSize==0`、多 memory 节点和 8/12/16GiB 布局；mi6spro 的 `0x2650` 二进制补丁只针对旧 `sheng-uefi`，不直接套用。当前构建的 SILICIUM_UEFI.fd 在 0x2650 处也不是该脚本期望的字节。
- 我们当前 10.36 GiB 的限制来自 ADT/DarwinBoot 的 9 GiB window 和当前 bootstrap 容量配置，不是 UEFI 的 `ddr_size` 检查。下一离线候选保留我们的 managed-window 机制：14 GiB window（`0x380000000`）、floor `0x880000000`、48 页 bootstrap、loader/generator 16 GiB 上限；低 bank 继续 outside adoption。该范围覆盖 bank1 空闲、当前 window 和高 4 GiB 区间，已知空闲上限约 15.275 GiB。
- 借鉴范围：48 页容量、把全部可用物理内存交给内核的目标、1 TB 的 `macos` 分区/455GiB Data 与 ShengUfs 查找补丁。若 14 GiB 主 window 在 bank1 稳定性失败，再把 kShimC/sheng-uefi 仅作为内存 handoff 适配层，内核仍用我们的。1 TB 分区脚本缺口和当前 `userdata` 约 971.42 GiB 保持不变，未执行分区写入。
- 报告已更新：`work/P1/memory16/REPORT.md` 与 `analysis-output.txt`；`DECISIONS.md`、`TASKS.md`、`HANDOFF.md` 已记录。未改核心代码、镜像或设备。

## 2026-12-14 21:56 同步 Codex 的 P1 成果补记

- Codex 已在 `docs/collaboration/CODEX.md` 和 HANDOFF 补记：下午 VM 已完成 macOS 27.3 内核与预链接、48 页表和 80 个 fileset 条目，并基于 P0-07 打包 P1-01 Chip48 候选；DTC/libfdt 和 3 个 LLVM 路径脚本也已修好。先前“v8 未构建”只针对后续 PR #183/kShimC 独立镜像，不指这些 P1 成果。
- DSH 复核共享产物哈希与 Codex 记录一致：内核 `f1e3d87a...8eb84c2`、P1-01 镜像 `92554526...08aca`。P1-01 未上机，仍是 9 GiB window，未解决 16 GB。
- 沿用现有层级：P1 产物为已完成离线成果；v8 仍无可核验产物；P0-07 是唯一实机验证基线；EZHY-002 的 14 GiB window 仅作 P0-07/P1 链的下一离线候选。`CODEX.md` 已存在，后续同步读取它和 HANDOFF。

## 2026-12-14 22:03 设备当前状态与 userdata 备份含义

- 用户确认平板现已正常使用，开机直接启动，不会掉入 Fastboot；当前不在 Fastboot。此前“先退出 Fastboot”的建议已失效，不再执行。
- 该反馈未附当前镜像名/启动链/内核 SHA，故只作为当前使用状态记录，不视为 v8 或 P1-01 的验收结果。Codex 最新记录仍为：P1 内核与 P1-01 候选离线完成、v8 无产物、P0-07 为已验证回退基线。
- “完整 userdata 备份位置”仅在将来缩小 Android userdata、创建 512GB `macos` 分区时需要：指把 Android 用户数据备份到平板之外的电脑硬盘或外接盘目录。当前不进行分区，不需要用户准备。
