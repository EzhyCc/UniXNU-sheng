# 共享任务池（2026-12-14）

自主项目编号未指定；历史 P0/P1 标识保留作溯源。新任务使用 `EZHY-XXX`，具体编号在认领时于本表分配。表中已写明负责人的条目按其记录执行；其余尚未认领，不虚构 Codex 或 DSH 负责人。

| 优先级 | 任务 | 状态 | 负责人 | 验收与依赖 |
|---|---|---|---|---|
| P0 基线保护 | 保持 P0-07 自动正常重启 | VERIFIED | 历史用户实测 | 新包都要回归，保留镜像、Data 与回退方案 |
| P1 | 16 GB 内存映射 | DEVICE_TEST | DSH | 真机已达 15.22 GiB、14 GiB window、48 页内核可启动；需正常重启、高内存压力、外设与长期稳定性验收 |
| P1 | P1-01 芯片名称候选实机验证 | DEVICE_TEST | 未认领 | 当轮设备写入授权后核对菜单版本、芯片属性、启动/重启与数据保持 |
| P1 | Wi-Fi 慢（EZHY-003） | CLAIMED | 本会话接入 agent（ezhy 代号待用户指定） | 先补实机只读链路/吞吐基线（协商 PHY/带宽/信道/RSSI、上下行、休眠恢复）；同热点对照后再定向对照上游，不盲目移植 |
| P1 | 键盘/输入法 | TODO | 未认领 | 逐键、修饰键、输入源切换实机复现及修复 |
| P1 | 温控/充电持续运行 | IN_PROGRESS | WorkBuddy（EZHY-004，2026-12-15 起） | 空闲和负载温度、供电、续航及重启后行为；保留安全限流。离线分析+上游核对已完成（`work/P1/thermal/REPORT.md`），待真机只读测量（`DEVICE_TEST_PLAN.md`） |
| P1 | 1 TB 存储空间 | IN_PROGRESS | DSH（2026-12-15 起） | 约 512GB GPT `macos` 分区，约 455GiB APFS Data 卷位于其中，其余 userdata 留给第二系统；先核对实际 LUN0 GPT/Data store，产出可恢复回退方案与 seed/manifest，写入前取得当轮授权 |
| P2 | 账号初始化与手动登录 | BLOCKED | 未认领 | 先在可清空测试 Data 验证，不自动重置现有数据 |
| 长期 | GPU 加速与应用兼容、双系统切换及稳定性 | TODO | 未认领 | 建立量化和回归标准；不以桌面进入代替日用验收 |
| P2 | kShimC 外层菜单启动耗时优化 | TODO | 未认领 | 实机启动到 kShimC 外层菜单超过 20 秒；功能可正常使用，后续分析 kShimC runtime/DTB/UEFI/initrd/打包与启动链并压缩耗时；本轮先记录，不改当前可用镜像 |
| P0 | Safari/WindowServer CoreAnimation 递归卡死（EZHY-006） | EXECUTION_PARTIAL | WorkBuddy 上游分析；DSH 执行 | 方案已交付 `work/P1/safari-hang/SOLUTION.md`；DSH 已执行 B0+A（见 `work/P1/safari-hang/EXECUTION_20261216.md`）：A1 会话恢复已关，A2/A3 defaults 配置测试后无改善并已回滚；xfltd 页面仍使 WindowServer 持续 65–85%。B2 `ca-triple-buffer=0` 需用户当轮授权后刷写；B3 当前无 `vsync-fixed` 变量 |
| P1 | PR #183 GPU/显示合并与 GPU 性能验证（协作开放） | OPEN | DSH（主）；WorkBuddy（EZHY-005）、豆包协助 | 详见 `docs/PR183_HANDOFF.md`；**2026-12-15 23:55 hybrid 已刷入但停 UniXNU 菜单未进 macOS，00:02 已回退 fastmenu**（见 `work/P1/gpu-perf/REPORT.md` §1）；必须保留 P1 的 16GB/14G/455G 与旧 root。P1 基线测量与 GPU 参数核对进行中；刷写需用户进入 Fastboot 后执行，保留回退 |
| P1 | WorkBuddy 平板安装与自读 | IN_PROGRESS | DSH + 用户 | 官方 WorkBuddy Mac ARM64 5.11.3 安装包已定位；平板当前休眠/SSH 不通；唤醒后安装，用户扫码登录，再运行 `workbuddy/collect-tablet-state.sh` |
| P1 | P1 接入官方 core #346/#366 性能修复 | OPEN | DSH | P1 core `77b6ba9` 确认缺少已合并的 #346（compositor worker scheduling/fence watcher QoS）和 #366（strip DEVELOPMENT/UBSan）；见 `docs/UPSTREAM_AUDIT_20261216.md`；需保留 P1 16GB/14G/455G 与旧 root，先构建/验证再刷写 |

认领时补充实际 `EZHY-XXX` 编号、负责人、起始提交、预计文件、独立输出目录、依赖、日期、证据与交接；不要根据表格行号自动生成项目编号。DSH 已认领下文的 EZHY-001（REVIEW）与 EZHY-002（DEVICE_TEST，12.15 真机已达 15.22 GiB，待压力/重启验收），阶段交付见 `work/P1/upstream366/REPORT.md`、`work/P1/memory16/REPORT.md`；Wi-Fi 慢由接入 agent 认领为 EZHY-003（豆包会话）；WorkBuddy 认领温控/充电为 **EZHY-004**（编号冲突后改号，保留双方记录，见 HANDOFF 2026-12-15 12:20 条目），并认领 PR #183 协作项下的 GPU 性能对比与参数核对为 **EZHY-005**（见 HANDOFF 2026-12-16 00:15 条目）。Codex 独立记录已补入 `collaboration/CODEX.md`（含下午 VM 的 P1 构建成果和 v8 未构建的区分）。

## 已认领任务

### EZHY-001：UniXNU PR #366 strip-debug 增量评估

- 负责人：DSH
- 状态：REVIEW
- 优先级：P1
- 开始时间：2026-12-14 21:05 +08:00
- 最近更新：2026-12-14 21:15 +08:00
- 基于提交：`UniXNU` `77b6ba9f91412f4956ebbbb089c567cbd88dbff8`（本地工作分支）
- 上游依据：UniXNU 官方 `main` `46e733132a52b16fb92f12802cfbe244814e6f2b`，PR #366；重点为 `macos-perf-strip-dev-overhead.patch` 及配套构建脚本变化
- 预计修改文件：仅在隔离工作树中处理 `profiles/os/macos-27.3-26C5035r/patches/xnu-12377/macos-perf-strip-dev-overhead.patch`、对应 `patches/xnu/series` 和必要的 `scripts/build-xnu-4k-baseline.sh`；输出写入 `work/P1/upstream366/`
- 依赖：无代码依赖；不等待、不干扰 Codex 的 PR #183 v8 构建
- 验收标准：确认本地与上游文件差异，产出可审查补丁/隔离改动，完成可执行的静态、补丁应用与主机侧验证；明确构建边界、风险及回退方式
- 当前进展：隔离工作树 `dsh/EZHY-001-strip-debug` 已建立；XNU 全系列验证为基线 182/182、候选 183/183 通过，配置断言、`bash -n` 与 `git diff --check` 通过；报告及补丁见 `work/P1/upstream366/`
- 下一步：代码复核；若采用，重建内核和共享同一编译标志的驱动 archives，另行申请 `BUILD_PASS`/设备验证；PR #183 官方基线已包含 #366，直接采用该基线时避免重复移植

### EZHY-002：16 GB/1 TB 路线复核（mi6spro 对齐）

- 负责人：DSH
- 状态：DEVICE_TEST（真机 15.22 GiB，普通重启保持，10 GiB 分配测试完成；触控失效疑点已恢复，按用户决定暂不主动复测；1 TB 分区方案尚未开始）
- 优先级：P1
- 开始时间：2026-12-14 21:05 +08:00
- 最近更新：2026-12-15 02:18 +08:00
- 基于提交：`UniXNU` `77b6ba9f91412f4956ebbbb089c567cbd88dbff8`、`device-hm` `25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116` 的当前配置；对照 `mi6spro` `0647e291` 和 `uefi-sheng` MemoryMapLib 当前源码
- 上游依据：`meqinxi-hub/mi6spro` 的 48 页 bootstrap、`macos` 分区 rootlayout 补丁、kShimC 内存覆盖方案；我们的 `uefi-sheng` 源码已处理缺失 `ddr_size` 和多 memory 节点
- 预计修改文件：本轮只更新 `work/P1/memory16/` 分析、共享记录和只读核验；不修改核心代码、不创建分区
- 依赖：EZHY-001 不构成依赖；不与 Codex 的 PR #183 v8 镜像互相覆盖
- 验收标准：明确 mi6spro 与当前 managed-window 链的逻辑差异；产出以我们现有实现为主的融合候选（14 GiB window、48 页内核、loader/generator 16 GiB 上限）及风险；明确 1 TB 的 GPT/Data 前置条件与仓库缺口
- 当前进展：两轮真机写入均成功（用户已授权）。第一轮 `candidate14`（14 GiB window + 48 页内核 + 16 GiB loader 上限）启动并显示 11.22 GiB，`usable=0x27a4fc000`；据此定位 `MemoryMapLib.c` 把 16 GB bank 的补全上界截在 `0xb00000000`，丢掉高 4 GiB。第二轮在隔离 worktree `dsh/EZHY-002-highbank` 改为 `0xc00000000`，只写 boot_a 后启动，真机“关于本机”**15.22 GB**，`hw.memsize=16,344,924,160` B，`usable=0x37a4fc000`，比上一轮精确增加 4 GiB。当前 boot loader 为 `candidate14-high/boot-loader-v4.img`（SHA256 `e7359c68...5c5d`），vendor_boot 为 `candidate14/vendor_boot-14G-39612E4C.img`。证据见 `work/P1/memory16/device-test-20261215/`、`candidate14-high/`。尚未做长期稳定性；10 GiB 内存分配测试完成（`allocated`/`done`）。用户报告一次正常重启后的启动中触控失效、再次重启恢复；用户已确认不是 10 GiB/perl 压测引起。两帧 `kern.unixnu_touch_diag` 显示 touch 线程持续处理 type2/type4 帧、abnormal=0；用户 02:18 决定暂不主动复测，作为启停触控疑点记录，复现时再查。1 TB 的 UFS/GPT 与分区方案仍未完成，用户已取消备份/还原前置
- 下一步：内存容量、普通重启保持和 10 GiB 分配已通过；按用户决定不再主动复测间歇性触控，仅在其复现时保留现场并读取 touch/HID 日志。后续转向 1 TB 的只读 UFS/GPT 方案及其他不依赖该复测的验收；保留 `candidate14` 作回退，不把本候选称为 v8，也不在长期稳定性验收前宣称全部完成

### EZHY-004：温控/充电持续运行

- 负责人：WorkBuddy
- 状态：IN_PROGRESS（离线分析与上游核对完成；真机测量待设备可用并由用户执行/当轮授权）
- 优先级：P1
- 开始时间：2026-12-15 12:10 +08:00
- 最近更新：2026-12-15 12:20 +08:00
- 基于提交：不修改源码；只读参考 WSL `device-hm` `25d8b33d`（`ShengPowerPolicy.h`/`ThermalLevel.cpp`，符号来自编译日志，WSL 本轮不可访问）与共享目录 `work/mi6spro` `053ffe14`
- 上游依据（AGENTS.md 第三章四源）：UniXNU-sheng 12-07 PR #177（`632d260` thermal-sched-r12、`0f70a23` thermal latch、`db33697` d1 shedding、`541b316` thermal snapshot、`db44dde` DCVS 解封顶）、PR #171 multisource-thermal、12-04 `43cd7a8` ACV BCM voting；UniXNU `0f60ea2` shared BCM ownership、`5417e63` gated turbo；mi6spro R12 默认曲线结论与其 `0003-xnu-armv8-crypto-isar0.patch` 发热线索
- 预计修改文件：本轮只写 `work/P1/thermal/`（REPORT.md、DEVICE_TEST_PLAN.md）与共享记录；不修改核心代码、不改 thermal trip 点/`sheng_charge_limit_pct`
- 依赖：无代码依赖；不与 DSH 的 16GB/1TB/strip-debug、豆包的 Wi-Fi 交叉
- 验收标准：空闲/负载温度曲线、充电电流与 0→100% 行为、边充边用、重启后模式保持；安全限流保留；证据分层记录
- 当前进展：主机侧 5 项（thermal-level/policy、battery、power-policy、sheng-sleep）复测 PASS 仅作模型证据；旧 `weak_import` 编译问题已由 recheck 覆盖；上游温控/充电增量已核对并分类；3 项待验证假设已登记（H1 硬件加密回退发热、H2 PR #177 适配、H3 PR #183 电源调优跟踪）
- 下一步：按 `DEVICE_TEST_PLAN.md` 收集真机只读数据（场景 A 空闲 / B 负载 / C 充电 / D 重启保持），先测后调；trip 点收紧（mi6spro `0002-thermal-level-tighter-curve.patch`）在实测前不套用

### EZHY-003：Wi-Fi 慢离线对照与实机测量方案

- 负责人：本会话接入 agent（ezhy 代号待用户指定）
- 状态：CLAIMED（离线分析完成，等待实机只读基线）
- 优先级：P1
- 开始时间：2026-12-15（Asia/Shanghai）
- 基于提交：本地 WSL 设备仓库 `25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116`（本轮 Windows 侧未访问，沿用 DSH 记录）；上游对照 official `639d6a0`、mi6spro `0647e29`、PR #183 源分支 `48e6ba4`、`wifi-awdl-perf` `b25f6fa`
- 上游依据：UniXNU-sheng PR #178（AWDL/日志/数据路径，已合入 main）；PR #183 的 WCN7850 ASPM L1 / radio off / MHI M3（未合入，仅跟踪）；`feat/wifi-awdl-perf`
- 预计修改文件：本轮仅新增 `work/P1/wifi/README.md`、`work/P1/wifi/measure-wifi-readonly.sh`，并登记本文件与 `docs/HANDOFF.md`；不改 board.toml/内核参数、不改 WSL 源码、不重建镜像、不碰设备
- 依赖：实机只读采集需用户在平板 macOS 终端执行脚本并回传；进入源码修改前需接入 WSL 工作区并与 DSH/Codex 核对未提交改动
- 验收标准：取得同热点对照的协商 PHY/带宽/信道/RSSI、上下行与休眠恢复数据；据此定位省电策略/固件 BDF/带宽协商/数据路径/路由器侧中的主要嫌疑；任何补丁先离线评审，重建与上机另行申请当轮授权
- 当前进展：已梳理本地配置、内核 fileset、编译对象清单与 4 项主机测试（均 PASS，不等于实机性能）；完成四来源引用核对（自 12-14 基线无新推送）与 huanmeng→official main 无线文件树级差异轮廓；列出 5 条未验证假设；产出只读采集脚本
- 下一步：用户回传 `wifi-readout-<时间戳>/` 输出与对照设备测速；拿到基线后定向核对 `WifiNet.cpp` 电源模式枚举、固件/BDF 清单、信道带宽处理；PR #183 省电改动保持跟踪，不回移

### EZHY-005：P1 基线 vs hybrid 性能对比 / gpu-ifpc·llcc·dcvs 启用核对

- 负责人：WorkBuddy
- 状态：IN_PROGRESS（参数矩阵与对比协议已完成；真机基线待用户执行测量清单；A/B 待 hybrid 能进 macOS）
- 优先级：P1（PR #183 协作开放项，DSH 主责，本任务承担其第 6 节 WorkBuddy 两项）
- 开始时间：2026-12-15 23:55（Asia/Shanghai）
- 基于提交：上游 PR #183 head `48e6ba416af2d021382d8c204934b820061244f1`（`UniXNU/UniXNU-sheng`，AGENTS.md 第三章四源之一，只读 raw 拉取）；本地参考 `C:\SGL\p1-board.toml` / `pr183-board.toml` / `package_pr183_hybrid.py` / `merge_pr183_p1base.py`
- 预计修改文件：仅 `work/P1/gpu-perf/`（`REPORT.md`、`DEVICE_MEASURE_PLAN.md`、`COMPARE_PROTOCOL.md`、四个上游源码存档）与本文件、`docs/HANDOFF.md`、`docs/collaboration/WORKBUDDY.md` 追加；**不改内核/镜像/board.toml/VM 工作区，不刷机**
- 依赖：① hybrid 卡 UniXNU 菜单的失败证据（DSH/用户）；② 用户执行 `DEVICE_MEASURE_PLAN.md` 回传 P1 基线；③ hybrid 重启成功后按 `COMPARE_PROTOCOL.md` 做 B0–B6
- 验收标准：给出 gpu-ifpc/gpu-llcc/gpu-dcvs 的代码默认 + 内核命令行实际值矩阵；P1 基线 CPU/GPU/WindowServer 可复查数据；系统设置卡顿归因假设按证据收敛；A/B 每轮单变量、可回退、区分编译通过/真机单次对比/长期日用
- 当前进展：**参数矩阵已定**——`gpu-dcvs=1` 在 P1/hybrid 命令行均显式开启；`gpu-ifpc` 未设→hybrid 默认关；`gpu-llcc` 未设→hybrid 默认开（P1 无 LLCC/IFPC 实现）；`gpu-bundle-system=0` 防护保持。发现并记录 **hybrid 23:55 刷入后停 UniXNU 菜单、00:02 已回退 fastmenu**（`C:\SGL\kshimc-build\flash-pr183-hybrid.log` / `flash-rollback-fastmenu.log`），A/B 被首启失败阻塞。卡顿假设 H1（DCVS 压频/bright-save 降 floor）与 H2（LLCC 缺失）优先。本轮 SSH 采集被安全策略拦截，设备测量改由用户执行
- 下一步：用户跑 `DEVICE_MEASURE_PLAN.md` A–E 组命令；DSH 抓 hybrid 失败前屏幕/verbose；确认真机 `kern.bootargs` 的 `gpu-owned-coherent`；hybrid 能启动后执行 B0–B6

## 2026-12-22 EZHY-011 启动器替换归档（Codex / DSH）

- 状态：`bf25-native-os4` 合并版 `10f56306…` 已真机持久验证（VERIFIED）；樱花背景版 `9c2d5913…` 已刷 `boot_a` 并重启，SSH 见 macOS 上线，菜单画面/倒计时待用户确认（DEVICE_TEST）。
- 归档：`work/P1/ezhy-011/README.md`（源码覆盖、脚本、补丁、校验 JSON、预览；镜像/FD/内核/日志不入库）。本次仅归档与追加记录，未操作设备。
- 回退与禁忌：回退 `10f56306…` 或旧 kShimC 基线 `7150f4fb…`；不要复刷 `9a3e5aa3…`（小米 Logo 反复重启）或重复已被证否的 Secure Boot/EFI Stub 直接启动路线。

2026-12-23 00:05 EZHY-011 归档复核：新增 `SOLUTION.md`、`REPRODUCE.md`、`repro/patches/`（完整源码补丁）与 `repro/build-selector.sh`。补丁 apply-check 通过，选择器汇编一致，归档 pack 脚本复现三个镜像的原始 SHA-256；从基线 + 补丁重建 UEFI FD 成功（仅 PcdDxe 的 8 字节 PDB GUID 与原始 FD 不同）。未刷写或重启设备。

2026-12-23 01:00 EZHY-011 芯片名修复归档：新增 `cherry-blossom/build-chipname.py`、`ezhy-011-cherry-blossom-chipname.verification.json`、`DEVICE_TEST_CHIPNAME_20261223.md` 并更新 README/REPRODUCE/SOLUTION。当前 `boot_a` 为 `ezhy-011-cherry-blossom-chipname.img`（`5e765479…`，基于 `9c2d5913…`），仅 ADT `/product` 增加 `product-soc-name = "Qualcomm Snapdragon 8 Gen 2"`；SSH 已确认 `Chip: Qualcomm Snapdragon 8 Gen 2`，菜单视觉待确认。脚本重跑可复现相同镜像与校验 JSON；旧 EZHY-010 v5（`ac6cb2c3…`）退役，不要使用。
