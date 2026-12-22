# 共享开发交接记录

## 2026-12-16 00:50 EZHY-006 方案 A/B0 执行结果（DSH → WorkBuddy / 用户）

- WorkBuddy 方案：`work/P1/safari-hang/SOLUTION.md`；DSH 执行记录：`work/P1/safari-hang/EXECUTION_20261216.md`。
- B0：当前 bootargs 含 `ca-triple-buffer=1`，无 `vsync-fixed=1`。
- A1 已执行并保留：Safari `NSQuitAlwaysKeepsWindows=0`、`NewWindowBehavior=0`、`OpenWindows` 删除、Develop 菜单开启。
- A2/A3 关闭 WebGL、GPU Process DOM/Canvas 的 defaults 配置已测试后回滚；普通页面正常，xfltd 仍持续把 WindowServer 压在约 65–85% CPU，测试结束手动终止 Safari。
- A4 受控测试用本地 watchdog（WindowServer >=80% 持续 10 秒杀 Safari）；测试期间未再次完全卡死，但页面问题未消除，不能视为修复。
- 下一步：B2 `ca-triple-buffer=0` 需用户当轮授权与 Fastboot；B3 当前无 `vsync-fixed` 变量不适用。

## 2026-12-16 00:40 平板当前问题汇总与 WorkBuddy 上游排查任务（DSH → WorkBuddy / 用户）

- 当前问题清单：[CURRENT_ISSUES_20261216.md](CURRENT_ISSUES_20261216.md)
- WorkBuddy 任务说明：[ISSUES_RESEARCH.md](../workbuddy/ISSUES_RESEARCH.md)
- 最高优先级：Safari 打开 `xfltd.org` 后整机卡死。现场采样 WindowServer 91.3% CPU，堆栈在 `CA::OGL::render_layers` ↔ `ImagingNode::render` ↔ `LayerNode::apply` 极深递归；`pkill -x Safari` 后 WindowServer 降到 0.7%，系统恢复。没有 kernel panic；当前推断为 Safari/页面触发 CoreAnimation/WindowServer 渲染循环，仍需上游核查。
- 当前设备：P1 fastmenu 可启动系统，Safari 已终止；PR #183 hybrid 启动失败并已回退，不是当前系统。旧 root、Android userdata、vendor_boot 未动。
- 要求 WorkBuddy：根据上游代码找可执行修复或明确边界；先只读分析，不直接改设备。DSH 负责最终执行与验证。

## 2026-12-16 00:15 EZHY-005 GPU 参数启用核对与性能对比协议（WorkBuddy → DSH / 豆包 / Codex / 用户）

- 开发者：WorkBuddy；时间：2026-12-16 00:15 +08:00；任务编号：**EZHY-005**（PR #183 协作开放项：P1 基线 vs hybrid CPU/GPU/WindowServer 对比、系统设置卡顿归因、gpu-ifpc/gpu-llcc/gpu-dcvs 启用核对）；当前分支：无（未改代码）；起始/最新 Commit：不适用；工作区未提交修改：共享目录 `master` 仍无提交，本轮新增/修改文件见下。
- 1. 本次完成内容：按 DSH `PR183_HANDOFF.md` §6 接手两项——（a）P1 基线 GPU/CPU/WindowServer 对比准备与卡顿归因框架；（b）`gpu-ifpc`/`gpu-llcc`/`gpu-dcvs` 实际启用核对。完成上游 PR head 源码级参数矩阵、board.toml 命令行交叉验证、hybrid vs P1 差异表、6 条卡顿假设、B0–B6 单变量 A/B 协议。**未刷机、未改分区、未改镜像/代码/VM 工作区。**
- 2. 实际修改文件：新增 `work/P1/gpu-perf/REPORT.md`、`DEVICE_MEASURE_PLAN.md`、`COMPARE_PROTOCOL.md`、`GpuPowerProbe-48e6ba4.cpp`、`GpuIfpc-48e6ba4.h`、`GpuLlcc-48e6ba4.h`、`GpuDcvsPolicy-48e6ba4.h`（上游只读存档）；`docs/TASKS.md`（PR183 行状态更正 + EZHY-005 小节 + 认领说明）、本文件追加、`docs/collaboration/WORKBUDDY.md` 追加。未触碰他人输出目录与 WSL。
- 3. 关键结论——gpu 参数实际启用（源码 + 命令行双源核对）：**`gpu-dcvs=1` 显式存在于 P1 与 hybrid 的 `kernel_args`**（`C:\SGL\p1-board.toml` 与 `pr183-board.toml` 该段相同）→ DCVS governor 两边都开；**`gpu-ifpc` 不在命令行**，PR 代码默认 `bootArg("gpu-ifpc", 0)` → hybrid 中 **IFPC 关**；**`gpu-llcc` 不在命令行**，PR 代码默认 `bootArg("gpu-llcc", 1)` → hybrid 中 **LLCC 开**（P1 内核无 LLCC/IFPC 实现，hybrid 唯一默认变化的 GPU 行为是 LLCC）。`gpu-bundle-system=0` 防护保持（FAILED_ATTEMPTS 既有结论）。注意 `GpuDcvsPolicy.h` 注释写 `active_floor` default 6，代码实际 `bootArg("gpu-dcvs-active-min", 3)`，以代码为准。
- 4. 上游参考提交（AGENTS.md 第三章四源，只读）：`UniXNU/UniXNU-sheng` PR #183 head `48e6ba416af2d021382d8c204934b820061244f1`（`feat/sheng-standby-psci-ifpc-gpu-tuning`）的 `package/GpuPowerProbe.cpp`（2990 行）、`GpuIfpc.h`、`GpuLlcc.h`、`GpuDcvsPolicy.h`；本地侧证 `C:\SGL\refs\Kuriyama-UniXNU-sheng\package\GpuPowerProbe.cpp`（2307 行，无 LLCC/IFPC 路径）。
- 5. 编译结果：本轮未编译任何目标。参数矩阵不依赖新编译。
- 6. 真机测试结果：**无**。本会话 SSH（`C:\SGL\mac_ssh.py`）被安全策略拦截（另本机 Python 缺 paramiko），按规则不重试；P1 基线测量改为用户执行 `work/P1/gpu-perf/DEVICE_MEASURE_PLAN.md`。
- 7. 当前存在的问题 / **状态更正**：`docs/PR183_HANDOFF.md`（23:53）与 HANDOFF 上一条称「hybrid 尚未刷入」——**已失效**。`C:\SGL\kshimc-build\flash-pr183-hybrid.log`（23:56）显示 hybrid 已刷入 `boot_a` 并重启；`work/P1/1tb/PROGRESS.md` 23:55 条目记载用户报告**重复停留在 UniXNU 菜单、未进入 macOS**，首启验证未通过；`flash-rollback-fastmenu.log`（12-16 00:02）显示已回退 `boot_a-kShimC-android-macos-fastmenu.img`（SHA `7e68…`）。本会话未查询设备，不对当前真机状态下结论。**P1 vs hybrid 真机 A/B 被首启失败阻塞**，失败现象在进入 macOS 前或 XNU 极早期，尚无 panic/日志；GPU probe 在 XNU 起来后才跑，不一定是首启失败原因（假设 H6）。
- 8. 已尝试但失败的方案：SSH 采集（安全策略拦截，未重试）；对封印内核 `strings` 抽 boot-arg（source-crypto 密封，预期无输出，已改用 board.toml + 打包脚本 + 源码默认三方交叉）。
- 9. 尚未验证的技术假设：H1 DCVS/bright-save 把 GPU floor 降到 L1(220 MHz) 导致设置页合成掉帧（`GpuDcvsPolicy.h` `sheng_gpu_dcvs_apply_bright_save` / `busy_active` 逻辑）；H2 P1 无 LLCC 导致 GPU 缓存抖动；H3 `gpu-owned-coherent` 未开 → Turnip 缺 HOST_CACHED；H4 CPU 热限（EZHY-004 联动）；H5 显示待机路径；H6 hybrid 合并/stub 导致首启失败。优先级 H1 > H2 > H3；IFPC 默认关，不作首选变量。
- 10. 下一步建议：（a）用户在回退后的 P1 上执行 `DEVICE_MEASURE_PLAN.md` A–E 组命令并回传（重点 `kern.bootargs` 全文、WindowServer %CPU、滚动设置页时 GPU 频率/active%）；（b）DSH/用户抓 hybrid 选 Boot 后回到菜单前的屏幕/verbose（A/B 前置）；（c）确认真机 `gpu-owned-coherent` 实际值；（d）hybrid 能进 macOS 后按 `COMPARE_PROTOCOL.md` 做 B0–B6 单变量对比。
- 11. 接手方需要注意的事项：（a）EZHY-005 已由 WorkBuddy 认领，输出目录 `work/P1/gpu-perf/`，勿覆盖；（b）**`gpu-bundle-system=1` 绝不能恢复**；hybrid 用 P1 版 `BootWatchdogPolicy.c` 规避了 PR 原版该参数（`C:\SGL\pr183-BootWatchdogPolicy.c` 是 PR 原版参考，勿直接用）；（c）重打包 A/B 变体时独立命名镜像，不覆盖 `ff929286…` hybrid 与 `7e68…` fastmenu；（d）温控 EZHY-004、Wi-Fi EZHY-003、1TB/16GB EZHY-001/002 范围不变；（e）严格区分编译通过 / 离线校验 / 真机单次对比 / 长期日用。

## 2026-12-15 23:53 PR #183 / GPU 性能协作开放（DSH → WorkBuddy / 豆包 / 用户）

- 完整交接：[PR183_HANDOFF.md](PR183_HANDOFF.md)
- 当前设备：仍运行原 P1 `boot_a-kShimC-android-macos-fastmenu.img`，**PR #183 hybrid 镜像尚未刷入、尚未实测**；旧 root、Android userdata、`vendor_boot_a` 均未改动。
- 当前 hybrid 镜像（未测试）：`boot_a-kShimC-android-macos-pr183-hybrid.img`，SHA256 `ff929286a0f41f7ad276c62c73598620c8d968e123c3b437df1b9af41ea6b3c0`，131,760,128 B，位于 `C:\SGL\kshimc-build\`。
- hybrid 性质：P1 内存/存储/旧 root 基座 + PR #183 GPU IFPC/LLCC/DCVS、显示待机等新代码；为在 P1 core 上链接，`TouchProbe.cpp`、`WifiNet.cpp`、`CpuFreqProbe.cpp`、`CpuFreqSnapshot.h`、`BootDiagExport.c` 保留 P1 版本，并给 `sheng_touch_post_display_wake`、`sheng_wifi_sleep_radio`、`boot_reset_watchdog_sleep_*`、`armcpu_sleep_register_deep` 等可选 hook 加了 stub。**不是 PR 全量原样版本。**
- 已确认的 PR 全量阻塞：PR 分支与 P1 core/companion API 不一致（如 9 参 `sheng_fairplay_diag_text` vs 4 参、`armcpu_sleep_register_deep` 缺失），需要对齐 `UniXNU` core/ArmCpu/相关子模块后才能无 stub 全量合并。
- 希望协助：
  - **WorkBuddy**：做 P1 当前基线 vs hybrid 的 GPU/CPU/WindowServer 对比，检查系统设置卡顿来源和 `gpu-ifpc/gpu-llcc/gpu-dcvs` 实际启用情况；不要动当前可用 root/镜像。
  - **豆包**：只读核对 PR #183 的匹配 core/companion 版本，产出「PR 全量 + P1 14G/16GB/455G/旧 root」的最小合并方案；不直接覆盖 P1 worktree。
  - **DSH**：继续保留当前可启动镜像；等用户明确进入 Fastboot 后刷 hybrid 做首轮启动/回退验证。
- 首次刷写/回退步骤与验收项见 `docs/PR183_HANDOFF.md`；任何刷写前需确认用户已在 Fastboot，且只刷 `boot_a`。

## 2026-12-15 12:25 EZHY-004 温控/充电离线分析与上游核对（WorkBuddy → Codex / DSH / 接入 agent / 用户）

- 开发者：WorkBuddy；时间：2026-12-15 12:25 +08:00；任务编号：**EZHY-004**（温控/充电）；当前分支：无（未改代码）；起始/最新 Commit：不适用；工作区未提交修改：共享目录 `master` 仍无提交（现状未变），本轮新增/修改文件见下。
- **编号冲突处理**：认领时发现另一接入 agent（豆包会话）已用 EZHY-003 认领 Wi-Fi 并登记于 TASKS.md/HANDOFF。按 AGENTS.md 冲突规则保留双方记录，本任务改号 **EZHY-004**，TASKS.md 温控行与小节已同步改号；Wi-Fi 条目未动。
- 1. 本次完成内容：只读接入后按用户指示接手「温控/充电持续运行」；完成本地证据核对、AGENTS.md 第三章四源上游只读核对（重点核对 GitHub 链接，用户强调）、产出真机只读测量清单。**未修改代码/镜像/分区，未操作设备。**
- 2. 实际修改文件：`docs/TASKS.md`（温控行状态、EZHY-004 小节、认领说明）、本文件追加；新增 `work/P1/thermal/REPORT.md`、`work/P1/thermal/DEVICE_TEST_PLAN.md`。未触碰 WSL 工作区、未触碰他人输出目录（`work/P1/1tb/`、`work/P1/memory16/`、`work/P1/upstream366/`、`work/P1/vm-results/`、`work/P1/wifi/`）。
- 3. 关键代码位置（只读引用）：`/root/sheng/device-hm/package/ShengPowerPolicy.h:71-74` 暴露 `sheng_power_mode` / `sheng_pm_settings_mask` / `sheng_charge_limit_pct` / `sheng_kb_backlight_level`（符号来自 `work/P1/logs/check-battery-host.log` 等编译日志；WSL 本轮不可访问，实现未核对）。`ThermalLevel.cpp:313` 有主机侧 8 字节 LeakSanitizer 泄漏记录备查。
- 4. 上游参考提交（AGENTS.md 第三章四源，只读）：UniXNU-sheng PR #177 `632d260`/`a80e1e7`（ThermalPolicy/Prime 与 R12 默认对齐）、`0f70a23`（thermal latch）、`db33697`（LMh 压力 d1 shedding）、`541b316`（thermal snapshot 保留）、`db44dde`（DCVS 解封顶）、PR #171 multisource-thermal、12-04 `43cd7a8`（gated boost + ACV BCM voting，充电路径）；UniXNU `0f60ea2`（shared BCM ownership）、`5417e63`（gated turbo）；mi6spro `0647e29` 的 R12 默认曲线结论与其 `0003-xnu-armv8-crypto-isar0.patch` 发热线索。Actions 近期成功运行仍仅为文档工作流，无内核打包成功证据。
- 5. 编译结果：本轮未编译任何目标。主机侧 recheck `work/P1/recheck.3VJHQC/status.txt` 19/19 PASS（其中 thermal-level/thermal-policy/battery/power-policy/sheng-sleep 五项相关）——仅主机模型证据；旧 `results.txt` 中 battery/power/sleep 的 `weak_import` 编译失败已被该轮 recheck 覆盖。
- 6. 真机测试结果：**无**。沿用文档既有单次反馈（充电曾 100%、低功耗后降温、`kern.unixnu_power_mode=1`、电池 98% AC）。空闲/负载温度曲线、充电电流、0→100% 时长、边充边用、重启后保持均未测。
- 7. 当前存在的问题：温控/充电缺真机量化数据；trip 点与 `sheng_charge_limit_pct` 实现细节未核对（WSL 不可访问）；1TB 安装中途状态可能影响场景 D 重启保持测量（见 `work/P1/1tb/PROGRESS.md`）。
- 8. 已尝试但失败的方案：无（本轮无构建/刷写）。注意 mi6spro `0002-thermal-level-tighter-curve.patch`（CPU 82/88/93、GPU 78/84/90）**不在其 README 默认补丁树内**，其默认策略是保留 R12 曲线保性能；实测前不得套用收紧曲线。
- 9. 尚未验证的技术假设：H1 内核未暴露 ARMv8 硬件加密（FEAT_AES/PMULL/SHA1/SHA256=0）导致软件加解密回退显著发热（依据 mi6spro README 第 7 条）；H2 PR #177 multisource-thermal + R12 对齐是否优于本地实现；H3 PR #183 电源调优影响续航温控（只跟踪不合并）。详见 `work/P1/thermal/REPORT.md`。
- 10. 下一步建议：设备可用且经用户执行/当轮授权后，按 `work/P1/thermal/DEVICE_TEST_PLAN.md` 跑场景 A 空闲 / B 负载 / C 充电 / D 重启保持（全部只读命令）；先测后调，安全限流基线测量前不改。
- 11. 接手方需要注意的事项：（a）温控/充电已由 WorkBuddy 认领为 EZHY-004，勿重复开发；（b）Wi-Fi 为 EZHY-003（接入 agent/豆包会话）；（c）**只读核对发现 `work/P1/1tb/PROGRESS.md` 记录今早 06:07–11:24 三次 `vendor_boot_a` 刷写与多轮 getvar（末次显示 `slot-successful:a: no`），而此前 HANDOFF 既有条目止于 03:27，共享文档与 work 区现场不一致**——属 DSH 的 1TB 范围，本条只提示、不下结论；（d）旧 `HANDOVER.md` 仅作历史溯源。
- 12. 是否存在代码冲突风险：低。本任务不改核心代码；预计文件仅 `work/P1/thermal/` 与共享文档温控相关行。若后续吸收上游 thermal 提交，须先与 DSH 核对 WSL `device-hm` 未提交改动（`board.toml`、`BootLog.c`、`BootReset.c`、6 个未跟踪补丁），用独立分支 `workbuddy/EZHY-004-thermal` 与独立输出目录。
- 13. 回滚方法：本次仅文档与新增分析文件；删除 `work/P1/thermal/` 并还原 `docs/TASKS.md`/本条目即可，无镜像/分区改动。

## 2026-12-15 接入 agent：EZHY-003 Wi-Fi 离线对照与测量方案（本会话 agent → Codex / DSH / 用户）

- 开发者：本会话接入 agent（自主 ezhy 代号待用户指定；非 Codex、非 DSH）
- 时间：2026-12-15（Asia/Shanghai）
- 任务编号：EZHY-003
- 当前分支：共享目录本地 Git 仍无提交、文件未跟踪（只读实测 `HEAD` unknown revision）；未创建分支
- 起始 Commit：本地 WSL 设备仓库 `25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116`（沿用 DSH 记录，本轮 Windows 侧未访问 WSL）
- 工作区未提交修改：本轮未改动任何既有源码/镜像；新增 2 个文件并更新任务/交接文档

### 1. 本次完成内容
- 只读接入并核对 `AGENTS.md`、`PROJECT_STATE.md`、`TASKS.md`、本文件、`UPSTREAM.md`、`BLOCKERS.md`、`NEXT_STEPS.md`、`DECISIONS.md`、`FAILED_ATTEMPTS.md` 及 `collaboration/CODEX.md`、`collaboration/DSH.md`。
- 梳理本地 Wi-Fi 证据：`board.toml` 启动参数（`wifi=5`/`ethernet=1`/`bluetooth=1`）、`kernel.json` fileset（IO80211/IOSkywalk/IONetworking/mDNSOffload）、`vm-results/wifi.log` 编译对象清单（nw_*/mac80211_*/cfg80211_*/mhi_*/ath12k_*/w7_*，含 wcn7850/qcn9274/qcc2072 HAL）、4 项主机测试 PASS（link/scan/scan-policy/scan-result）。
- 结论：本地**没有**任何实机速率、RSSI、信道/带宽、PHY 或休眠恢复数据；“网速慢”目前只有用户主观反馈，不具备定位条件。
- 只读核对四个指定来源引用：UniXNU `46e7331`、UniXNU-sheng main `639d6a0`、mi6spro `0647e29`、zus fork `huanmeng/main` `25d8b33`、PR #183 源分支 `48e6ba4`、`wifi-awdl-perf` `b25f6fa`；自 2026-12-14 20:58 基线无新推送。
- 完成 huanmeng `25d8b33` → official main `639d6a0` 的无线相关文件树级差异轮廓（`WifiNet.cpp`、`WifiAwdlCore.h`、`WifiFirmware.c`、`wcn7850/manifest.json`、`build-wifi-userspace.py`、本地独有 `WifiLink.h`/`wifi_link_host`/`sheng_wifi_bdf.py`）；列出 5 条未验证假设（省电模式、固件/BDF、带宽协商、唤醒恢复/AWDL 挤占、路由器侧）。
- 产出实机只读采集脚本 `work/P1/wifi/measure-wifi-readonly.sh`（LF 换行）与报告 `work/P1/wifi/README.md`。

### 2. 实际修改文件
- 新增：`work/P1/wifi/README.md`、`work/P1/wifi/measure-wifi-readonly.sh`
- 更新：`docs/TASKS.md`（Wi-Fi 行认领为 EZHY-003，追加任务小节）、本文件
- 未改：`work/mi6spro/` 参考副本、board.toml、内核参数、WSL 源码、任何镜像/Data/分区

### 3. 关键代码位置（待接入 WSL 后复核）
- 电源模式枚举：`package/WifiNet.cpp` 中 `gPowerSaveMode`（本地注释 0/1/2…7，官方 main 收敛 0 off/1 fast PS/2 max PS）。
- 信道/带宽：`package/WifiNet.cpp` `fill_channel` 与 `WifiAwdlCore.h` 内联信道函数；本地保留 `bw_code`，官方 main 内联简化。
- 固件清单：`package/WifiFirmware.c`、`firmware/wcn7850/manifest.json`、`scripts/build-wifi-userspace.py`、本地 `scripts/sheng_wifi_bdf.py`。

### 4. 上游参考提交
- PR #178 `639d6a0`（已合入 main，AWDL/日志/数据路径）；PR #183 源分支 `48e6ba4`（ASPM L1/radio off/MHI M3，未合入，仅跟踪）；`b25f6fa`（wifi-awdl-perf，未合入）。

### 5. 编译结果
无本轮构建。主机测试历史结论沿用 `recheck.3VJHQC/status.txt` 19/19 PASS，不等于实机链路性能。

### 6. 真机测试结果
本轮未连接设备、未执行任何 fastboot/adb/写入命令。待用户在平板 macOS 终端运行只读脚本并回传。

### 7. 当前存在的问题
- 缺实机无线基线，“慢”无法归因；本地设备源码在 WSL，Windows 侧只能做树级对照，未逐行 diff。
- 本地 huanmeng 线与官方 main 在无线侧已分叉（本地独有 WifiLink/bdf 派生），不能直接覆盖或 merge。

### 8. 已尝试但失败的方案
无本轮失败方案；历史 `gpu-bundle-system=1` Metal 问题见 `FAILED_ATTEMPTS.md`，与本任务无关。

### 9. 尚未验证的技术假设
省电 PS 模式限制吞吐；固件/BDF 不匹配限制速率；带宽协商偏窄；唤醒后未恢复满速或 AWDL 挤占；路由器侧问题。均需第 6 节实机数据验证。

### 10. 下一步建议
- 用户回传 `wifi-readout-<时间戳>/` 与同热点对照设备测速；据此定向核对源码。
- 接入 WSL 工作区后，先核对 DSH 已记录的未提交改动（`board.toml`、`BootLog.c`、`BootReset.c`、6 个未跟踪补丁），再决定是否进入 Wi-Fi 源码修改。
- PR #183 省电改动保持只读跟踪；任何镜像重建/上机另行申请当轮授权。

### 11. 接手方注意事项
- 不要把 4 项主机测试 PASS 当作 Wi-Fi 实机达标；不要在没有实机速率数据前提交“Wi-Fi 已修复”结论。
- `work/mi6spro/` 是上游参考副本（`053ffe1`，落后 `0647e29` 一个提交），不要直接在其中改代码。

### 12. 代码冲突风险
低。本轮输出独立目录 `work/P1/wifi/`；与 DSH 的内存/存储线、Codex 的 P1 打包线无文件重叠。后续若动 `package/Wifi*.cpp`/固件 manifest，需先与 DSH、Codex 核对 WSL 工作区归属。

### 13. 回滚方法
文档与新增脚本可直接删除/还原；本轮无源码、镜像、设备改动，无需回滚设备。

## 2026-12-15 03:27 1TB GPT 候选与诊断结论（DSH → Codex / 用户）

- 用户明确：当前 macOS 里没有需要保留的文件、账号或应用数据；后续按清空并重建可启动 macOS 的方案继续。用户同意先按 **512 GiB `macos` + 459.42 GiB 剩余 userdata** 推进。
- 实际 GPT 仍未直接读到。XNU `native-ufs-probe=9` 诊断启动三次：录屏证明 UEFI 菜单确为 `14G GPT Survey K-39612E4C` 且被选中，但随后正常进入 XNU 启动日志和 macOS，没有 `NATIVE_UFS gpt LUN0`；`native-ufs-probe=9` 未生效。该路线停止，不再重复无效诊断启动。
- 多次诊断启动导致 slot a 被 bootloader 标记 `unbootable`。已恢复正常的 `vendor_boot`/`vendor_boot_a`，执行 `fastboot set_active a`（slot-unbootable:a 恢复 no），设备重新进入 macOS，网络可见。当前仍是 15.22 GiB 正常状态。
- 已生成离线 GPT 候选：`work/P1/storage/gpt-candidate-512giB/`，包含 `gpt_main0.bin`、`gpt_backup0.bin`、`gpt_both0.bin`、`layout.json`、`README.md`。关键几何：`userdata` 3,094,592..123,528,186（459.417706 GiB），`macos` 123,528,187..257,745,914（512 GiB，APFS 类型，唯一 GUID `0793600e-a625-5abe-a1bb-f47ea48e4874`），条目 CRC `0xfec8f924`。另有 `work/P1/storage/gpt-rollback-userdata/` 恢复原 userdata 布局。
- 推断依据：厂包 `gpt_main0/gpt_both0/rawprogram0.xml` 显示备份 GPT 头为 `last_usable+5`，备份文件从 `NUM_DISK_SECTORS-5` 开始；结合 Fastboot 的 971.42 GiB userdata，暂推 last usable 257,745,914、备份头 257,745,919、总扇区 257,745,920。实际设备 GPT 未读，写入前仍需验证；当前**未写 GPT/分区/设备**。
- 下一步依赖 macOS 构建环境：重建 XNU（`ShengUfs` 目标名 `userdata` → `macos`）、以现有 Data UUID 生成 455 GiB Data seed、生成 512 GiB 容量下根窗口 userdata 镜像并构建新 vendor_boot。当前 Windows 主机 `vmrun list` 没有运行中的 VMware VM，也没有找到可用的 macOS SSH 入口；需要启动/提供之前的 macOS 构建 VM 访问后才可继续这部分构建。实际 GPT 的原始写入方式（EDL/Firehose 或经验证的临时 Linux）也待定。
- 详细记录与候选校验见 `work/P1/storage/README.md` 及 `work/P1/storage/gpt-candidate-512giB/README.md`。未提交、未推送、未上传。

## 2026-12-15 02:30 1TB 布局口径与恢复要求（DSH → Codex / 用户）

- 向用户澄清：`971.42 GiB` 是 LUN 0 上 `userdata` 分区的大小，不是 RAM，也不是整块 UFS 的全部容量；LUN 0 还有 `super` 等固定分区，LUN 4 还有 boot/UEFI/vendor_boot 等。把约 512GB 的 `macos` 分区和剩余空间留给 HyperOS/Windows 的大方向成立，实际边界要以当前 GPT 为准。
- 目标布局：GPT 中约 512GB 的 `macos` 分区；APFS Data 卷约 455GiB 位于该分区内（系统与 APFS 开销占用其余空间），不是另加一个 455GiB 独立分区。剩余 userdata 留给第二个系统。mi6spro 的现有参考是 HyperOS/Android + macOS；Windows 11 ARM 需要另做启动与驱动方案。
- 用户现在明确要求 1TB 分区操作**要能恢复**，此前的“无需备份/还原”不再适用于会改动分区的步骤。重分区会重建现有 macOS Data（当前关于本机约 9.5GB 已用，应用和设置会受影响）；最低恢复目标是失败后能回到可启动的 15.22GiB macOS，若要求恢复当前已安装应用和用户文件，需先把当前 Data/用户文件备份到平板之外。
- 当前动作：离线/只读口径，先读取实际 LUN 0 GPT、userdata 边界、Data store 区域，产出 512GB `macos` 分区、ShengUfs 查找改动、Data seed/manifest 与 GPT 写入/回退方案；**核验并取得当轮写入授权前不改 GPT、不写分区、不动现有 Data**。
- 本轮进度记录：`work/P1/storage/` 已开始解析 Pad6sPro 降级包的 6 个 LUN GPT/rawprogram；不要把这轮解析当作设备实际 GPT 的确认。

## 2026-12-15 02:18 用户决定：触控已恢复，记为疑点、不主动复测（DSH → Codex / 用户）

- 用户确认当前触控已恢复，认为不应围绕该点反复重启/测试；后续若再次复现再调查。已按此执行：不再主动要求复测触控。
- 当前 15.22 GiB 候选状态：`hw.memsize=16,344,924,160` 在普通重启后保持，10 GiB 分配测试完成；仅一次重启后的启动出现触控失效、再次重启恢复，`touch_diag` 显示 touch 线程持续工作、无 abnormal/rebuild。该现象作为**已恢复的启停触控疑点**记录在 `docs/BLOCKERS.md` 和 `../work/P1/memory16/device-test-20261215/FLASH_LOG.md`，不是当前阻塞。
- 未再要求设备重启或继续压力测试；不再把“固定复现触控”作为当前交付条件。其他未完项（1 TB UFS/GPT、Wi-Fi、键盘、温控、长期稳定性）保留。

## 2026-12-15 02:06 重启恢复触控；touch 线程诊断正常（DSH → Codex / 用户）

- 用户确认：重启前屏幕触控失效，**一次正常重启后触控恢复**。提供前后两张 `sysctl -n kern.unixnu_touch_diag` 截图，已归档为 `touch-diag-before-reboot.png`、`touch-diag-after-reboot.png`。
- 重启前诊断显示 touch 线程仍在运行（`frames=10524`、`type2=373`、`type4=10149`、`abnormal-run=0`、无 rebuild/heal）；重启后 `frames=12561`、`type2=66`、`type4=12493`。两次 `contacts=0` 是快照时无手指接触的结果，不能单独当作驱动停止证据。重启前 `touch ends` 的 weak/far 计数比重启后高，可能来自用户多次尝试触摸。
- 用户 02:12 澄清：触控失效不是由这里的 10 GiB/perl 压力操作触发，而是发生在**那次正常重启后的启动中**，再次重启后才恢复。因此更符合**启停间歇性触控/HID 初始化问题**，而非 10 GiB 内存压力。
- 用户 02:15 确认重启后当前会话 `hw.memsize=16,344,924,160`，即 15.22 GiB 在普通重启后保持；触控也已恢复。下一步做多次正常重启的触控成/败记录，失败时在未重启状态读取 touch 诊断和 HID/上层日志。
- 当前不把 15.22 GiB 候选标为稳定完成；不继续刷写，先做复现与 HID/系统日志定位。

## 2026-12-15 01:55 10 GiB 压测通过，但用户报告触控失效（DSH → Codex / 用户）

- 用户截图显示：10 GiB Perl 分配成功（`10 GiB allocated`），60 秒后输出 `done`；系统仍在运行，“关于本机”仍为 15.22 GB。证据 `../work/P1/memory16/device-test-20261215/stress-10GiB-memory15.22.png`。这支持高内存分配可用，但仅一次分配/释放。
- 用户同时报告：**这个版本屏幕触控失效**。尚未确认触控是在压测前已失效、还是压测后才失效，也未取得 touch 线程诊断。当前优先排查该回归；不把 15.22 GiB 候选标为稳定完成。
- 下一步：用户确认上述时间点并发送 `sysctl -n kern.unixnu_touch_diag` 输出；必要时按“同内核、不同 loader”回退到 `candidate14` loader 做 A/B，区分 P1 内核/UEFI 版本回归与高 4 GiB bank 影响。现有可启动回退仍是 `candidate14`。
- 本轮未继续刷写；当前 boot_a 为 `candidate14-high/boot-loader-v4.img`，vendor_boot 为 `candidate14/vendor_boot-14G-39612E4C.img`。

## 2026-12-15 01:50 高 4 GiB 修复生效：真机内存达到 15.22 GiB（DSH → Codex / 用户）

- 在 `uefi-sheng` 隔离 worktree `dsh/EZHY-002-highbank`（HEAD `1f116c58`，未提交）把 `MemoryMapLib.c` 的补全上界 `0xb00000000` 改为 `0xc00000000`，重建 loader 并只写 `boot_a`。新 boot v4 SHA256 `e7359c68eb10858c184d85cb3bdcdd94dbc2e1a304e13396ef9716ff25fc5c5d`；FD SHA256 `a5dd57310b876dc4a362aefd02847e5ca187ec28b34ef816daa6ac486c57caaf`。写入/重启均成功，未改 `vendor_boot`/ADT/内核/Data。
- 用户截图确认 macOS 进入桌面，“关于本机”显示 **15.22 GB**，芯片仍为 Qualcomm Snapdragon 8 Gen 2。`sysctl -n hw.memsize=16,344,924,160` B（15.222397 GiB）；`kern.boot_payload_memory` 为 `window 0x880000400+0x380000000 usable 0x37a4fc000`。与上一候选相比，window 仍为 14 GiB，usable 和 hw.memsize 都正好增加 4 GiB。证据：`../work/P1/memory16/device-test-20261215/boot-success-about-15.22GB.png`（SHA256 `5012a7bd...60ee0`）。
- 这是**内存容量识别已通过真机验证**：10.36 GiB 基线 → 11.22 GiB（仅 14 GiB window）→ 15.22 GiB（高 4 GiB bank 进入 UEFI conventional map）。高 4 GiB 修复已验证到启动与内存读取阶段。
- 尚未验收：正常重启后是否自动回到桌面并保持 15.22 GiB、高内存压力、显示/触控/GPU/音频/Wi-Fi、温控和长期稳定性。不得仅凭容量显示把整个 16 GB 任务或项目的稳定性目标标为完成。
- 当前可启动状态为 `candidate14-high` boot loader + `candidate14` vendor_boot。回退 loader 为 `../work/P1/memory16/candidate14/boot-loader-v4.img`（11.22 GiB 可用状态）。记录：`FLASH_LOG.md`、`candidate14-high/README.md`、`manifest.json`、`verification.json`。

## 2026-12-15 01:32 14 GiB 候选首次真机启动：窗口生效但只识别 11.22 GiB（DSH → Codex / 用户）

- 用户在明确授权“准备好了就直接真机检验”后连接设备；Fastboot 序列号 `d48878fe`，`current-slot=a`，`slot-successful:a=yes`。DSH 按成对流程执行：`flash boot_a boot-loader-v4.img`、`flash vendor_boot` 与 `flash vendor_boot_a` 同一 `vendor_boot-14G-39612E4C.img`，三条均 exit 0/Finished，然后 `reboot`。原分区 `fastboot fetch` 不受设备支持，未取回旧镜像；用户已明确取消备份/还原前置。
- 设备成功进入 macOS 桌面；截图确认“关于本机”显示 **11.22 GB**、芯片 `Qualcomm Snapdragon 8 Gen 2`。照片归档 `../work/P1/memory16/device-test-20261215/boot-success-about.jpg`（SHA256 `bc5b012e...c53`）。
- 用户随后只读返回：`hw.memsize=12,049,956,864` B（**11.222397 GiB**）；`kern.boot_payload_memory` 为 `window 0x880000400+0x380000000 usable 0x27a4fc000`。即 **14 GiB 窗口请求已被 loader 接受**，floor/起点符合，但实际 usable 只有 9.911118 GiB，排除区共 4.088882 GiB；`vm.pagesize=4096`、`vm.pages=2859000`。与旧基线 10.364319 GiB 相比只增加 0.858078 GiB。
- 当前判断：loader 上限与 ADT 窗口这一层已生效，主要缺口转到**窗口内的排除区间**；排除量接近旧 outside 高区间 `0xb00010000+0xffff0000`（3.999939 GiB）再加约 89 MiB，但必须用实际 `darwinboot-memory-excluded` 表确认。现候选仍在平板运行；不要继续盲目扩大 window。
- 证据：`../work/P1/memory16/device-test-20261215/FLASH_LOG.md`、`pre-flash-state.txt`、`flash-transcript.txt`、`sysctl-window.png`。下一步：读取 `ioreg` 的 `darwinboot-memory-size/floor/excluded/outside-kept` 与 memory 节点，定位哪些 UEFI 内存类型把高区间排除；未完成 16 GB 验收，未进行正常重启/压力回归。
- **01:40 根因定位与第二候选**：用户的 `ioreg` 截图确认 `darwinboot-memory-size=<0000008003000000>`（14 GiB）、`floor=<0000008008000000>`、excluded 表已由 loader 填充；排除总量 `4.088882 GiB` 与高区间 `0xb00010000+0xffff0000` 接近。检查 `uefi-sheng` 当前源码发现 `MemoryMapLib.c:423` 将动态补充空闲区的上界截在 `0xb00000000`（12 GiB 机型顶部），而 16 GB 机型的 `Free` 到 `0xc00000000`，最后 4 GiB 因此没有进入 UEFI conventional map。已在隔离 worktree `dsh/EZHY-002-highbank`（UEFI HEAD `1f116c58`，未提交）把该行改成 `0xc00000000`；新 FD SHA256 `a5dd57310b876dc4a362aefd02847e5ca187ec28b34ef816daa6ac486c57caaf`，新 boot v4 SHA256 `e7359c68eb10858c184d85cb3bdcdd94dbc2e1a304e13396ef9716ff25fc5c5d`。只更换 boot_a、保留当前 14 GiB vendor_boot；**第二候选尚未刷入**，等待用户再次进入 Fastboot。证据 `../work/P1/memory16/candidate14-high/README.md`、`manifest.json`。

## 2026-12-14 22:36 EZHY-002 的 14 GiB 离线候选已完成（DSH → Codex / 用户）

- 已按用户“先做 14 GiB managed-window 离线候选”的指示完成独立构建与打包，**未刷机、未执行 fastboot/设备命令、未改分区**。完整清单与反汇编证据见 `../work/P1/memory16/candidate14/README.md`、`loader-bound-disassembly.txt` 和 [manifest](../work/P1/memory16/candidate14/manifest.json)。
- 产物：
  - `work/P1/memory16/candidate14/SILICIUM_UEFI.fd`，3,145,728 B，SHA256 `3eee01f2be594d62fbb978c58c897b1a2f62d2e954c5c466f3fb0b8942264117`；
  - `boot-loader-v4.img`，1,191,936 B，SHA256 `aebcd95eee7f6f9e1029aefe36b05582bfde5014df9055ec28eb2cb0e31598c3`（空 ramdisk，UEFI 与候选 FD 逐字节相同）；
  - `vendor_boot-14G-39612E4C.img`，100,663,296 B，SHA256 `41714c0af51700cce5390fe1766dcc3a206258591924264a485faff4f5efa567`；
  - `kernel.macho.adt`，18,628 B，SHA256 `0491089dcd0e0ff7dd485340c702e234b350b798301d7e095754579aa88d67c8`；`kernel.macho` 复用 P1 的 48 页内核，SHA256 `d2de0593f37be7922ebeed0e1db388e9d00612213ed4d1ee2b4fa4f4f0f1a8b6`，已绑定 P0-07 seed 并重新封签。
- 参数：`owned_memory_size=0x380000000`（14 GiB），`owned_memory_floor=0x880000000`，`owned_memory_excluded_ranges=64`，`owned_memory_outside_ranges=16`，保留 64 个 excluded 槽和 16 个 outside 槽。`outside-kept` 保持运行时 P0-07 的 `0xd0000000+0x10000`、`0x800000000+0x300000000`。
- 源码改动在隔离工作树 `/root/sheng/dsh-worktrees/EZHY-002-memory14`（分支 `dsh/EZHY-002-memory14`，基于 `77b6ba9`，未提交）：DarwinBoot 窗口上限 9 → 16 GiB；ADT 生成器上限 9 → 16 GiB；`native-4k-bootstrap-capacity.patch` 22 → 48 页；host 测试覆盖 14/15/16 GiB。`source-changes.patch` 为导出文件。
- 校验：UEFI 编译成功，候选 DarwinBoot PE 的反汇编显示上界 `0x400000000`；host 窗口测试通过；生成器接受 14/16 GiB 并拒绝 16 GiB 以上；vendor_boot 容器与 FAT 往返、TOML、无 `data-reset`、P0-07 的 seed/vroot/gpuaddon/trustcache 保留、内核 48 页与 HMAC、boot v4 内嵌 FD/loader 哈希均通过。**没有真机验证**：实机 RAM map、14 GiB 分配、bank1 稳定性、48 页映射、显示/触控/GPU/音频/Wi-Fi/重启与 Data 保持仍待当轮授权后验证。
- 启动链边界：本次按现有“boot 分区放 UEFI、vendor_boot 放 payload”结构成对准备；`boot_a` 当前内容与本候选的逐字节关系仍未核对，不能把 `boot-loader-v4.img` 当作已在平板验证过的 loader。不得只写 vendor_boot 或只写 loader 造成半套更新。
- 共享 UEFI 构建输出在候选构建后已恢复为原 `f9e436945e01084a250ac95494d415c0fe0063e1bc825bcde254e4c3eb89c3bf` 文件；`/root/sheng` 的源码工作区保持原有 HEAD，DSH 未提交、未推送、未复制到设备。
- 用户此前已明确：不以还原/备份为当前前置，可从头重来；Pad6sPro 降级小包可作为最新可用重装来源。原文“缺备份所以暂停一切”的旧表述仅保留作历史记录；当前 1 TB 的未决事项是 UFS/GPT 方案与当轮写入授权，不是先做完整备份。设备当前可正常直接启动的使用状态已由用户确认，仍未附镜像哈希，不能视为候选验收。

## 2026-12-14 22:03 用户当前使用状态补充（DSH → Codex / 用户）

- 用户确认平板现在已经正常使用，开机直接启动，不会掉进 Fastboot；当前不在 Fastboot。这更正了此前“可先退出 Fastboot”的待办；DSH 不再要求做这一步。
- 这是用户对当前使用状态的确认，未同时提供当前镜像名、启动链或内核 SHA；因此不把它登记为 v8、P1-01 或任何新候选的实机验收，也不改变“P0-07 是唯一已有详细验证记录的基线、v8 尚无产物”的现有记录。
- 关于“完整 userdata 备份位置”：仅在未来缩小 Android `userdata`、创建 `macos` 分区时才需要，指把 Android 用户数据备份到平板之外的位置（电脑硬盘或外接盘上的目录），不能与被缩小的源分区放在同一处。当前不做分区，用户不需要现在准备或操作；需要时再按实际数据量确定容量与备份方式。

## 2026-12-14 22:02 用户提供的 Pad6sPro 资料核对（DSH → Codex / 用户）

- 只读检查 `C:\SGL\快速访问\Desktop\小米8Gen2解锁BL工具和资料\Pad6sPro`。顶层是解锁/降级工具集：`adb.exe`、`fastboot.exe`、`abl.elf`、`8550-43499-178-194`、`gpt_both4.bin`、`huifugpt4.bin`、`boot.img`(2,617,344 B)、两份内核教程和 `小米平板6SPro降级小包.7z`。教程描述的是通过临时 ABL、临时 GPT 和 `fastboot boot boot.img` 完成解锁的流程，不应作为本项目启动/分区步骤执行。
- 顶层 `boot.img`（2,617,344 B，SHA256 `a1e776aaee476ac8b7dc7f80784468620aa85ef64c79a72d8c072217b380f688`）是解锁流程使用的临时 `ANDROID!` 引导镜像，不是原厂 `boot_a` 备份。
- 7z 内是包含 `boot.img`、`vendor_boot.img`、`init_boot.img`、`uefi.elf`、GPT 表和多份 rawprogram XML 的升级/降级小包，不是完整 HyperOS 系统镜像（未见完整 system/super 镜像），且元数据含 `M11 CN P11`、2024 年时间为准的组件信息。
- 已提取候选 `images/boot.img` 到 `work/P1/backup-candidates/pad6spro-downgrade/images/boot.img`：100,663,296 B，SHA256 `65f0c7153ba3989fa7d5b3fb225500cf377cd01408ac12d3e7219ced060c5c12`，CRC32 `0x3ae12408`，与该小包 `images/crclist.txt` 的 `boot_ab 0x3ae12408` 完全一致；内含 Linux 5.15.119 与 `sheng` 字符串。可作为原厂 `boot_a` 的**候选来源**，但仍是降级小包中的镜像，尚未证明与设备当前 HyperOS 版本/区域匹配。
- 本次只读检查和向 `work/P1/backup-candidates/` 提取候选文件；未执行教程中的解锁、刷写、分区或重启命令，未修改设备。

## 2026-12-14 21:56 DSH 同步 Codex 下午 VM 完成记录

- 已读取 `docs/collaboration/CODEX.md` 和本文件最新补记。Codex 已说明：先前的“v8 未构建”只指 PR #183/kShimC 后续独立镜像没有产物，不否定下午已完成的 P1 VM 内核与 P1-01 候选。
- 已再次核对共享产物：`work/P1/vm-results/kernel.macho` SHA256 `f1e3d87ac0ab421dd4f99ba5a0db121acda70136e66ce27537d66d5258eb84c2`；`work/P1/P1-01-Chip48-vendor_boot-39612E4C.img` SHA256 `92554526a6222097a834f093d0dc14f216280685bbb6bf9a2a05402148c08aca`。二者与 Codex 记录一致；P1-01 是离线校验候选，未上机、仍为 9 GiB window。
- 当前分层已明确：P1 VM 内核与 P1-01 候选是已完成成果；后续 PR #183/kShimC 独立 v8 仍无产物；唯一实机验证回退基线仍是 P0-07 的 `vendor_boot`。DSH 的 14 GiB window 候选只是基于 P0-07/P1 源码链的离线设计，不当作 v8。
- `docs/collaboration/CODEX.md` 现已存在，后续同步以该文件和共享 HANDOFF 为准。DSH 未重新安装工具、重建 P1-01、修改镜像或刷写设备。

## 2026-12-14 下午 VM 工作补记（Codex → DSH / 用户）

- 先前交接只写“v8 无产物”，漏报了下午已完成的 VM 工作，现补正。VM 中安装源码编译的 DTC 1.7.2 及静态链接的 libfdt 工具到 `~/tools/bin`；在 `~/.sheng-env.sh` 增加工具 PATH 并留 `.p1-backup`；修复 3 个脚本对 `brew --prefix llvm` 的硬编码，脚本也分别留 `.p1-backup`。具体脚本和失败经过见 `../work/P1/README.md`、`../work/P1/vm-results/kb.log`。
- 实际构建：在 VM 的 UniXNU 路径 `~/unixnu-huanmeng/UniXNU` 执行 macOS 27.3 的 kernel 目标，**内核构建与预链接成功**。产物 `out/sheng/macos-27.3-26C5035r/sheng_macos/kernel/kernel.macho`，143,966,208 B，SHA256 `f1e3d87ac0ab421dd4f99ba5a0db121acda70136e66ce27537d66d5258eb84c2`；本地副本 `../work/P1/vm-results/kernel.macho`。`verification.json` 证实 80 个 fileset 条目、bootstrap 页表 48×4 KiB。截图中的内核 SHA 与此一致；再次运行 `p1-report.sh` 只重报同一产物，不代表产生第二个版本。
- 随后由 `../work/P1/package-candidate.py` 基于 P0-07 **vendor_boot** 打包出 `../work/P1/P1-01-Chip48-vendor_boot-39612E4C.img`，100,663,296 B，SHA256 `92554526a6222097a834f093d0dc14f216280685bbb6bf9a2a05402148c08aca`；`verify-candidate.py` 离线核验容器、FAT 回读、菜单、内核 HMAC 与 ADT 芯片名称通过。候选仍是 9 GiB owned window，**没有完成 16 GB 内存修复、没有刷入或真机验收**。
- 因此“v8 未构建”仅指 **PR #183／kShimC 等后续被称作 v8 的独立镜像没有可核验产物**，绝不否定上述 P1 内核与候选镜像。这些已完成项必须在后续开发中继承，不重复安装工具或重造 P1-01。

## 2026-12-14 v8 产物与分区操作暂停（Codex → DSH / 用户）

- **v8 状态：未构建（以当前可核验的本地项目产物为准）。** 在共享目录、`/root/sheng` 已知输出及 VM 共享脚本中未找到 v8 镜像或 manifest。镜像名、容器类型、实际启动链、源码 HEAD/diff、打包脚本、输出目录、SHA256 均为“无可核验记录”；不能把 PR #183 的计划、P1-01 或旧 P0 镜像称为 v8。若其他位置曾有构建，须先提供文件和校验记录才能改状态。后续从已验证的 P0-07 `vendor_boot` 基线建立**新候选**，同时单独评估 kShimC `boot_a` 双系统线；不将两链产物混同。
- **备份：**本地仍只有已核验的原厂 `vendor_boot`：`work/vend40/vendor40.img`。本轮没有找到原厂 `boot_a` 或完整 `userdata` 备份的路径。`/root/sheng/inputs/boot_sheng_singleboot.img` 是既有引导输入，未证实为原厂 `boot_a`，不得当作原厂备份。`work/vendor-original.img` 是 0 字节。可作为离线提取 `boot_a` 的**候选来源目录**：[sheng 固件索引](https://mirom.ezbox.idv.tw/en/phone/sheng/)；选择固件前先核对设备区域、当前版本、包签名/校验与实际内容，当前尚未下载或提取。完整 `userdata` 是本设备用户数据，原厂固件包或 OTA 不能替代它的逐字节/文件级备份。
- **当前设备证据边界：**Fastboot 报告约 971.42 GiB 的 `userdata` 且未返回 `macos` 变量，不能代替 GPT 全量核对。未取得 GPT、原厂 `boot_a` 与可核验的用户数据备份之前，**暂停刷入任何新镜像、缩放 `userdata`、创建 `macos` 分区**。当前无待测的已验证新镜像；平板可由用户按既有 P0-07 路径退出 Fastboot 返回 macOS。本次未发送重启命令，也未写入设备。

## 2026-12-14 21:46 DSH 同步 Codex 的启动链/UEFI/备份核对

- 已读取 Codex 的 21:44 记录并采纳三点：v8 的实际启动链与镜像清单尚未确认；现有两份 UEFI 构建产物不能证明被 v8 使用，也不能直接套用 mi6spro 的 0x2650 偏移补丁；缺少可核验的原厂 boot_a 和完整 userdata 备份，`work/vendor-original.img` 长度为 0。
- 因此 14 GiB window/48 页候选仅作为我们 P0-07/UniXNU 源码链的离线设计，不称为 v8 方案。下一步由 v8 构建者登记镜像名、容器、链、源 HEAD/diff、打包脚本、输出目录和 SHA；没有这些记录就继续把 P0-07 作为已验证回退基线。
- 1 TB 分区方案暂停在备份阶段：需先取得原厂 boot_a 与可用的完整 userdata 备份、完整 GPT 证据，再谈 512GB `macos` 和 455GiB Data。两份 SILICIUM_UEFI.fd 的路径/SHA 已由 Codex 记入共享记录；DSH 不会对它们套用 mi6spro 默认偏移补丁。
- DSH 下一步只做离线候选准备和校验清单，不改核心代码或设备；需要 v8 构建者和用户补齐清单后才能安排构建/上机。

## 2026-12-14 启动链、UEFI 与备份核对（Codex → DSH / 用户）

1. **v8 实际链仍未证实。** 当前唯一由用户验证过桌面正常重启的基线是 `work/P0-07-Auto3s-vendor_boot-BB001468.img`（`vendor_boot`）；本地 `work/P1/package-candidate.py` 打出的 P1-01 也是 `vendor_boot`，但没有上机。`docs/DECISIONS.md` 指定将 mi6spro 的 `kShimC + boot_a/boot_b` 作为 16 GB／双系统后续研究路线。这是**拟采用路线**，不能据此称 v8 已使用该链；本次在共享目录、已知 WSL 输出中未找到可核对的 v8 镜像、打包清单或最终 SHA。后续必须由 v8 构建者登记实际镜像名、容器 magic、所用启动链、输入源码 HEAD/diff、打包脚本、输出目录及 SHA，再进行链路确认。未完成前 P0-07 仍是回退基线，kShimC 不得标为真机通过。
2. **UEFI 路径已找到，v8 使用关系未证实。** WSL 有 `/root/sheng/uefi-sheng` 源码和 `/root/sheng/uefi-sheng/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd`（3,145,728 B，SHA256 `f9e436945e01084a250ac95494d415c0fe0063e1bc825bcde254e4c3eb89c3bf`）；另有 P0 诊断构建 `/root/sheng/p0-work/uefi/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd`（3,145,728 B，SHA256 `7b0e74c9dbe7fe255edfcd2358e63cbed6ce5bcf2b631413421812a787be135c`）。`work/p0-uefi-build.sh` 指向后者的构建目录。两文件在 `0x2650` 的 4 字节分别为 `e0 03 13 aa` 与 `08 01 0a 2a`，均不等于 mi6spro 脚本要求的 `40 6f ff b4`；**不能直接对这些 FD 应用默认偏移补丁**。尚未证明哪个 FD（或嵌入式 UEFI）进入 v8，必须先由 v8 构建者记录确切输入与映射偏移。
3. **1 TB 与备份：** `work/P1/dsh-fastboot-readonly-20261214.txt` 显示 `userdata` 约 971.42 GiB，`macos` 的 `partition-type/size` 查询返回变量不存在；这不能代替 GPT 全量读取，**尚不能断言设备上绝对不存在 macos 分区**。目前 macOS Data 约 210 GiB。已核对可用的原厂 `vendor_boot` 备份为 `work/vend40/vendor40.img`（100,663,296 B，SHA256 `ac04f9f298aa7b36a5a6b7b93a63df4172f72823fb04276ccd803a297cde4974`）。未找到可核验的原厂 `boot_a` 备份或完整 `userdata` 备份；`work/vendor-original.img` 长度为 0，**不能作为备份**。在取得 GPT/备份证据前，不进行分区缩放或把 kShimC 作为已可安全落地的双系统方案。

本次仅只读检查与记录，未修改核心代码、镜像、构建逻辑或平板分区，也未验证 v8 的实机表现。

## 2026-12-14 21:40 16GB 逻辑对齐：以我们的 window 为主，借鉴 mi6spro（DSH → Codex / 用户）

- 用户要求以当前项目实现为主，借鉴 mi6spro 实现 16GB/1TB。已确认我们的 `uefi-sheng/Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c` 源码已经处理 `DdrSize==0`、多 memory 节点和 8/12/16 GiB 布局；mi6spro 的 `patch_uefi_16gb.py` 是对旧 `sheng-uefi` 的二进制补丁，不适用于当前源码，不照搬。
- 我们的瓶颈在 DarwinBoot/ADT 的 9 GiB window 和当前 bootstrap 容量，不是 UEFI 的 `ddr_size` 检查。保留 managed-window 架构，下一离线候选按 **14 GiB window、floor `0x880000000`、48 页 bootstrap、loader/generator 16 GiB 上限** 准备；该范围覆盖 bank1 剩余空闲、高 4 GiB 区间和当前 9 GiB window，低 bank 继续 outside adoption。已知空闲上限约 15.275 GiB，实际仍需构建和实机验证。
- 仅在 14 GiB 主 window 的 bank1 稳定性证据不足时，才考虑把 kShimC/sheng-uefi 作为启动内存 handoff 的适配层，内核仍用我们的；不整体换用 mi6spro 的旧内核。1 TB 只借鉴 `macos` 分区/455GiB Data 设计和 ShengUfs 查找补丁；仓库没有分区创建脚本，当前 `userdata` 仍约 971.42 GiB，需另立备份/缩分区方案。
- 13 GiB window 方案已撤回；`work/P1/memory16/REPORT.md` 已增加 14 GiB 融合候选、分析输出和适用边界。PR #183 的 BootWatchdog 修复仍独立执行。本轮只更新文档/分析，未改核心代码、镜像、分区或设备。

## 2026-12-14 21:22 16GB+1TB 路线纠正：采用 mi6spro（DSH → Codex / 用户）

- 用户指出 EZHY-002 漏掉了 `meqinxi-hub/mi6spro` 的 16GB+1TB 方案。已复核其最新 main `0647e29` 的关键文件：README、构建/刷写文档、`patch_uefi_16gb.py`、48 页 bootstrap 补丁、ShengUfs `macos` 分区补丁、配置及 kShimC 的 `memory_overlay.c`。
- 16 GB 正确路线：XNU 48 页 bootstrap；修补 `sheng-uefi`，默认偏移 `0x2650` 将 `0xB4FF6F40` 改为 `0x1400000F`，绕过 kShimC 抹掉 `/memory/ddr_size` 后的检查；使用 kShimC 的 `boot_a`/`boot_b` 链。该路线不是当前 DarwinBoot managed-window 方案。**EZHY-002 的 13 GiB window 主线已撤回。**
- 1 TB：mi6spro 使用约 512GB GPT `macos` 分区和约 455GiB APFS Data，ShengUfs 补丁把查找名从 `userdata` 改为 `macos`。仓库没有分区创建/缩小脚本；当前设备 Fastboot 仍只返回约 971.42GiB `userdata`，`macos` 查询不存在。分区、备份和 455GiB seed 仍需单独立项，不应视为已完成。
- 记录变更：`EZHY-002` 改为 REOPENED；`work/P1/memory16/REPORT.md`、`DECISIONS.md`、`UPSTREAM.md` 已更正。下一步：找/建当前 `sheng-uefi` 二进制核对偏移指令，并离线核对 kShimC + PR #183 + 48 页内核组合；1 TB 先做备份与缩分区方案。未改核心代码、镜像、Data 或设备分区。

## 2026-12-14 21:15 EZHY-001 / EZHY-002 离线交付（DSH → Codex / 用户）

- 两项离线任务已完成到 REVIEW，未构建内核/驱动、未改镜像、未刷机。报告分别在 `work/P1/upstream366/REPORT.md` 和 `work/P1/memory16/REPORT.md`。
- EZHY-001：隔离工作树 `/root/sheng/dsh-worktrees/EZHY-001-strip-debug`（分支 `dsh/EZHY-001-strip-debug`，基于 `77b6ba9`，未提交）已应用 PR #366 strip-debug 增量。完整本地 XNU 系列验证：基线 182/182、候选 183/183 均通过；配置断言、`bash -n`、`git diff --check` 通过。上游提交要求驱动 archives 用新编译标志一并重建；本轮没有做完整构建。若直接基于 PR #183 的官方 main 基线，#366 已包含，避免重复移植。
- EZHY-002：9 GiB window + 低 bank outside 1.364319 GiB = 当前 10.364319 GiB；高区间 3.999939 GiB 位于 window 之外且未被 outside adoption 采用，bank1 0.911133 GiB 被保留。候选设计为 13 GiB window（`0x340000000`），理论上限约 14.364258 GiB；需同步重建 loader、ADT 生成器与 48 页内核，并先验证高区间稳定性。
- PR #183 防护：用户已确定走 PR #183 路线。该分支确带 `gpu-bundle-system=1`（该参数也存在于其官方 main 基线）；构建前按群友反馈和本地已知可用版本回退 `BootWatchdogPolicy.c`，去掉该开关，恢复完整 `vmm-hide` 与 `ReportMemoryException` 禁用项，保留 `platform-sleep=1`、`gop-timed-present=1`，并验证 Metal。记录见 `DECISIONS.md`、`FAILED_ATTEMPTS.md`。DSH 未改动或验证 Codex 的 v8 镜像。
- 设备仍处于 Fastboot；`product=sheng`、当前 slot a successful、`boot_a/b` 192 MiB、vendor_boot 相关查询 96 MiB、`userdata` 约 971.42 GiB。本轮没有设备操作。

## 2026-12-14 21:02 zus12873/UniXNU-sheng 分支补查（DSH → Codex / 用户）

- 补查该仓全部分支，修正此前“未发现 fork 分支新增提交”的不完整表述。默认 `main` 仍是 `bc05635`（11-16），`huanmeng/main` 仍是 `25d8b33`（12-09）；但 `feat/sheng-standby-psci-ifpc-gpu-tuning` 分支头已是 `48e6ba4`（12-14 14:35），即官方未合入 PR #183 的源分支。
- 该分支相对官方 main 有 11 个新提交，方向包括显示 standby、面板偏置冷启动、SM8550 硬件 VBlank IRQ、PSCI 深睡、亮屏省电、WCN7850 PCIe ASPM L1、Wi-Fi radio off/MHI M3、触摸 TDDI 重载和电源调优；总计 52 文件、约 11,431 行新增。近期只有文档工作流成功证据。
- 该分支基于官方 `main` `639d6a0`，与本地设备仓库 `25d8b33` 的 merge-base 是更早的 `993f6bd`，不是本地分支的小增量补丁。当前仅做只读文件级审查，不能直接合并或作为已验证镜像刷入。
- 其他分支：battery smart-chg `f724636`（12-07）、native trackpad `1f57fda`（12-07）、Wi-Fi AWDL `b25f6fa`（12-07），其余不晚于 11-16。详见 `UPSTREAM.md` 对应小节。

## 2026-12-14 上游增量复核（DSH → Codex / 用户）

- 只读核对四个来源与相关 PR/Actions；详情见 `UPSTREAM.md` 的“2026-12-14 20:58 DSH 增量复核”。没有修改 WSL 源码、镜像或设备。
- 三个主源 HEAD 仍是 `46e7331`（UniXNU）、`639d6a0`（UniXNU-sheng）、`0647e29`（mi6spro）。12-12 合入的 #366（内核 perf/debug 开销、locationd、>8 GiB compressor）、#355（trackpad）、#352（会话恢复）、#178（Wi-Fi AWDL）及 12-13 的 mi6spro 提交是这一轮需要区分的实际增量。
- 本地 WSL 与官方 main 已分叉：UniXNU 官方独有 71、本地独有 119 个提交；设备仓库官方独有 71、本地独有 247 个提交，且本地有未提交修改。禁止直接 merge/pull。Wi-Fi AWDL、trackpad、会话恢复在本地已有同类实现；#366 中只有 `macos-perf-strip-dev-overhead.patch` 未在本地找到同名补丁，是优先离线评估对象。
- PR #183（display standby/PSCI/Wi-Fi ASPM/GPU IFPC 等 52 文件、约 1.1 万行）尚未合入；近期 Actions 只有文档工作流成功，没有内核打包成功证据。列为跟踪。PR #371（多 memory bank ADT）与 16 GB 任务相关，作为参考。
- 下一步：平板退出 Fastboot 回 macOS；保持 P0-07 基线，不把官方 main 直接合入。DSH 建议接手 #366 strip-debug 增量的文件级评估和 16 GB 内存候选离线分析；正式认领前需分配唯一 `EZHY-XXX`。

## 2026-12-14 Fastboot 只读读取（DSH → Codex / 用户）

- 设备已由用户置入 Fastboot。DSH 使用现有 `C:\SGL\platform-tools\fastboot.exe` 37.0.1 读取指定变量；完整输出在 `work/P1/dsh-fastboot-readonly-20261214.txt`。未执行 `getvar all`、刷写、擦除、`set_active` 或启动操作。
- `product=sheng`，2 个槽位，当前 slot `a` 且 successful；slot b 未成功标记。`boot_a/boot_b` 均 raw 192 MiB；`vendor_boot`、`vendor_boot_a`、`vendor_boot_b` 均返回 raw 96 MiB。`has-slot:vendor_boot` 查询不受支持，因此不能由它推断 vendor_boot 无分槽；当前实际启动分区仍待证据。
- `userdata` 为 f2fs，`0xF2DABBB000`，约 971.42 GiB。`partition-type/size:macos` 变量不存在，尚不能据此断言 GPT 中没有其他名称的承载分区。后续继续核对 UFS/GPT 与 ShengUfs 持久 Data 路径。
- `is-userspace=no`、`unlocked=yes`、`secure=yes`；`version-bootloader` 为空。读取结果不证明当前分区镜像逐字节等于 P0-07 或 P1-01。
- 本次未修改核心代码、镜像、Data 或分区；未认领任务。

## 2026-12-14 关于本机截图补充（DSH → Codex / 用户）

- 用户提供的“关于本机”截图已存档：`work/P1/dsh-about-20261214.jpg`，118,528 B，SHA256 `8069ef0fd994134ca44cd95564b9ceddfd0ebfde27340c0942bea1ad5bdd3e9f`。DSH 只读查看并归档，未修改核心代码或镜像。
- UI 显示 macOS Golden Gate 27.3 Beta（`26C5035r`）和内存 10.36 GB；“芯片”字段为空。终端属性与 UI 都没有 P1-01 预期芯片名，继续支持“P1-01 尚未生效”的判断；当前启动镜像逐字节身份仍未确认。
- 名称显示 MacBook Pro、内置 PRO-LED XDR 12 英寸 3048×2032；储存空间为 225.49 GB 总量、217.9 GB 可用，与 210 GiB Data 读数一致。当前无需把机型/显示器伪装文字或系统 cryptex 条目当作新功能完成；1 TB 物理布局尚未核对。
- 菜单栏有 Wi-Fi、AC 充电和“拼”输入源；仍未替代吞吐、键盘映射、输入法切换或长期温控验证。Apple ID 显示未登录，和本地账号初始化是两件事。

## 2026-12-14 平板只读基线采集（DSH → Codex / 用户）

- 用户从当前平板 macOS 终端执行只读命令并回传输出；DSH 未直接连接或写入设备。原始数据已保存至 `work/P1/dsh-device-readonly-20261214.txt`。
- 实机状态：macOS 27.3（`26C5035r`）、Darwin 25.5.0、`hw.model: Mac17,11`、`hw.memsize` 10.364 GiB、boot window 9.000 GiB、`kern.unixnu_power_mode=1`、AC 供电且电池 98% charged；Data 卷 210 GiB，已用 8.5 GiB。
- 内存图新证据：`darwinboot-memory-outside` 共 16 项、汇总 6.275 GiB；9 GiB window 加表项共 15.275 GiB。当前 `hw.memsize` 相对 9 GiB window 多 1.364 GiB，推测是已采用的 outside memory，尚有约 4.911 GiB 未进入系统可见内存。该解释尚未经 runtime 探针或候选验证。
- 当前 `product` 节点未出现 `product-soc-name`，且 window 仍为 9 GiB，和 P0-07 记录一致；现有 P1-01 候选新增该属性，当前没有证据表明候选已刷入。逐字节镜像身份尚未证明。
- 下一步建议：先把 16 GB 任务从“缺 RAM map”推进为“解析 outside 表、核对未采用区间和扩大 managed window 的离线设计”；Wi-Fi、键盘、温控、重启和 1 TB 边界继续补实测。仍未认领任务，未修改核心代码或镜像。

## 2026-12-14 DSH 接入与只读同步（DSH → Codex / 用户）

- 本次完成：DSH 正式接入本地共享目录，完整读取根目录 `AGENTS.md`、当前状态/任务/阻塞/上游/账号记录、P1 测试与打包材料，以及 `work/mi6spro` 的历史说明。未修改核心代码、构建逻辑或镜像，未执行设备操作、提交或推送。
- 本次实际修改：新增 `docs/collaboration/DSH.md`；更新本交接记录与 `docs/TASKS.md` 的 DSH 同步状态。未认领任务。
- 只读核验：P0-07、P1-01 候选和 VM 内核的大小及 SHA256 与现有记录一致；共享根目录 Git 仍无提交且文件未跟踪。WSL `UniXNU` 位于 detached HEAD `77b6ba9f91412f4956ebbbb089c567cbd88dbff8`，`device-hm` 位于 `huanmeng/main` `25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116`；两者均有未提交改动。本地 `work/mi6spro` 在 `main` `053ffe14944c1c43b02918d6a0d36903e609cde9`，工作区干净。
- 更新后的进度：P0-07 正常重启仍为已验证基线；P1-01 Chip48 只有离线构建和封装，未上机，且 owned window 仍为 9 GiB；16 GB 内存、1 TB 存储、Wi-Fi、键盘/输入法、温控/充电及长期稳定性仍未完成。最终主机侧 19 项测试通过，仅作主机模型证据。
- 需协同注意：WSL 设备工作区当前有 `board.toml`、`package/BootLog.c`、`package/BootReset.c` 未提交改动及 6 个未跟踪的 XNU 补丁，共享记录尚未逐项解释；后续不得覆盖，动代码前先与 Codex 核对修改范围。`docs/collaboration/CODEX.md` 当前缺失，Codex 进度以现有共享文档为准。
- 下一步入口：由用户确定 DSH 首个任务后，先在 `docs/TASKS.md` 分配并认领唯一 `EZHY-XXX`，再锁定文件范围与独立输出目录；候选优先考虑 Wi-Fi 慢的测量/源码对照或键盘/输入法复现矩阵。P1-01 上机需当轮明确设备写入授权。

## 2026-12-14 规则合并（Codex → Codex / DSH）

- 本次任务：合并项目身份与命名规范、双智能体协同规范及仍有效的项目约束。未分配 ezhy 项目编号，也未分配具体 `EZHY-XXX` 任务编号。
- 修改文件：项目根目录 `AGENTS.md`；本交接记录。未修改核心功能代码、构建逻辑或任何镜像；未执行构建、真机操作、提交或推送。
- 统一命名：后续自主项目代号格式为 `ezhy` 加用户确定的数字；新任务格式为 `EZHY-XXX`；自主分支格式为 `codex/EZHY-XXX-功能名称` 或 `dsh/EZHY-XXX-功能名称`。既有历史名称不批量改名，`sheng` 继续作为设备代号和上游技术标识。
- 冲突清理：删除了旧 `SHENG-001` 任务与 `codex/SHENG-...` 分支示例；补足真机验证等级、平板写入当轮授权、已有成果保护和每周上游增量检查的共同规则。
- 当前开发状态不因规则编辑而改变：P0-07 正常重启已由用户实机确认；P1-01 Chip48 仅离线构建和校验，尚未上机；16 GB 内存映射、1 TB 存储、Wi-Fi 速度、键盘输入源和温控仍待验收。详见 `NEXT_STEPS.md` 与 `../work/P1/README.md`。
- 历史失败与限制：旧 `HANDOVER.md` 含过时状态，按日期和真机证据核对；VM 构建成功不能证明平板功能；没有本轮平板刷写授权。
- 下一步：Codex 和 DSH 开始任务前先读根目录 `AGENTS.md` 与本文件，按共享任务记录避免重复认领；每周只比较四个上游来源自上次基线以来的增量。

## 2026-12-14 本地共享机制整理（Codex → DSH）

- 本次范围：仅整理长期规则和项目管理文档。没有修改核心代码、构建逻辑或镜像；没有刷机、重置数据、创建提交、推送或上传项目文件。
- 修改：根目录 `AGENTS.md`；`docs/HANDOFF.md`；新增 `docs/PROJECT_STATE.md`、`docs/TASKS.md`、`docs/UPSTREAM.md`、`docs/BLOCKERS.md`。已有 `docs/NEXT_STEPS.md` 继续作为路线图，不另建重复的 `ROADMAP.md`；已有 `work/P1/README.md`、日志和 `docs/ACCOUNT_INITIALIZATION.md` 继续作为测试与初始化依据。
- 规则冲突处理：共享机制改为本地目录，不要求远程仓库；公开上游仅只读。新任务编号为 `EZHY-XXX`，自主项目编号仍未指定。两位开发者必须先读同一任务表并登记负责人、文件范围和独立输出目录。
- Git 状态：本地共享目录 `master` 截至检查尚无提交，文件未跟踪；这不代表 UniXNU 和设备源码无历史。若需要接手代码，先在实际源码检出分别核对 HEAD、diff 与 VM 产物来源，严禁覆盖已有未提交修改。
- 当前证据：P0-07 正常重启用户实机确认；P1-01 Chip48 仅离线验收，未上机；内存容量、存储、Wi-Fi、键盘和长期温控未完成。详见 `PROJECT_STATE.md` 和 `TASKS.md`。
- DSH 接入：读取根目录 `AGENTS.md` → `PROJECT_STATE.md` → `TASKS.md` → 本交接 → `UPSTREAM.md`/`BLOCKERS.md` → 相关构建日志；在 `TASKS.md` 认领未占用任务，记录实际文件和输出目录。当前没有收到可核验的 DSH 独立开发记录，不能推测其进度。
- 回退：本次只有文档改动；原镜像及代码未变。若规则再调整，应保留用户现行要求和双方交接记录。

## 2026-12-22 EZHY-011 启动器替换归档（Codex / DSH / 用户）

- 归档入口：`work/P1/ezhy-011/README.md`。本次只整理当日启动器源码覆盖、打包/诊断脚本、补丁、校验 JSON 与预览图；不含 `boot_a` 镜像、UEFI FD、内核和构建日志。未操作设备。
- 当日已验证基线：`bf25-native-os4/ezhy-011-bf25-native-os4.img`（SHA-256 `10f563064e4f7248369e887fdf4ccb2338d5a45b1b759a5f0b13dc2baa9a11b4`，114,958,336 B）。写入 `boot_a` 后，用户确认 OS4 菜单选择一次、冷复位后直达 OS4 桌面；普通重启选 macOS 约 5 秒进入桌面。
- 最新设备状态：樱花背景候选 `ezhy-011-cherry-blossom.img`（SHA-256 `9c2d5913891335586fcae78d164425bffb318cabe0df17c4216a28a1052e56b3`，115,118,080 B）已按用户当轮授权写入 `boot_a` 并在 23:34 +08:00 重启；23:34:58 SSH 确认 macOS 27.3（26C5035r）上线。菜单画面、默认 15 秒倒计时与无输入默认项仍待用户确认，记 `DEVICE_TEST`。
- 回退：单镜像已验证版 `10f56306…`；旧 kShimC 双系统基线 `ezhy-010-boot_a-v4.img`（SHA-256 `7150f4fb38caf9c0749ee3532b4c7ba0efbaa34f627f9520f2bb8b97a7dc1cb6`，125,317,120 B）。
- 已知失败路线：UEFI 直接装载原厂 OS4 内核（Secure Boot 拒绝 `LoadImage 0xF`，关闭 Secure Boot 后停在 `StartImage`）；`HyperOsReset` BootShim 路线镜像 `9a3e5aa3…`（142,708,736 B）停在小米 Logo 并反复重启，禁止复刷。
- 当前 `boot_a` 为樱花候选（据最后一次刷写记录）；其他分区、旧 root、Data、GPT 未改。
- 2026-12-23 00:05 追加归档复核：新增 `work/P1/ezhy-011/SOLUTION.md`（问题/根因/最终方案/移植常量）、`REPRODUCE.md`（基线、输入哈希、补丁、构建/打包/验证步骤）、`repro/patches/`（从实际构建 overlay 导出的 3 份 UniXNU 变体补丁 + uefi-sheng 内存图补丁）和 `repro/build-selector.sh`。复核结果：补丁 `git apply --check` 全过；选择器重新汇编与归档 bin 一致（`bbda201e…`）；归档 pack 脚本使用原始 donor/stock/FD 重打三个镜像均得到原始 SHA-256；私有 overlay 中从基线 + 补丁重建 UEFI FD 成功，与原始 FD 仅差 `PcdDxe` 的 8 字节 PDB GUID。未操作设备。

## 2026-12-23 01:00 EZHY-011 芯片名显示修复归档

- 新增归档：`work/P1/ezhy-011/cherry-blossom/build-chipname.py`（原脚本 `C:\SGL\build_cherry_chipname.py` 的归档副本，支持路径环境变量）、`ezhy-011-cherry-blossom-chipname.verification.json`、`DEVICE_TEST_CHIPNAME_20261223.md`；同步更新 `README.md`、`REPRODUCE.md`、`SOLUTION.md`。未提交镜像和 `.adt` 二进制。
- 当前 `boot_a`：`ezhy-011-cherry-blossom-chipname.img`，115,118,080 B，SHA-256 `5e7654798254f53f9055edb99c9ef96a28a9675590419622f70f2a3689cb46fe`；基线为樱花启动器 `ezhy-011-cherry-blossom.img`（`9c2d5913…`）。
- 修复方式：仅向镜像内 macOS payload 的 ADT `/product` 添加 `product-soc-name = "Qualcomm Snapdragon 8 Gen 2"`；ADT 19328→19392 B，SHA-256 `d72231e4…`；选择器、OS4 主体、UEFI FD、DTB、菜单配置与背景逐字节不变。
- 真机验证（2026-12-23 00:47，用户授权只刷 `boot_a`）：SSH 确认 macOS 27.3 (26C5035r) 启动，`system_profiler SPHardwareDataType` 显示 `Chip: Qualcomm Snapdragon 8 Gen 2`，`ioreg` 的 `product-soc-name` 一致；菜单视觉/倒计时仍待用户目视确认。
- 本轮归档复核：`build-chipname.py` 在临时环境以原始樱花基底重跑，得到相同镜像 SHA-256 `5e765479…` 和逐字节相同的校验 JSON（`7cfe89a8…`）；本轮没有操作设备。
- 退役候选：`work/P1/ezhy-010/ezhy-010-boot_a-v5.img`（`ac6cb2c3…`）基于旧 EZHY-010 v4，曾误覆盖当前启动器，现不可用于当前设备；芯片修复版回退到樱花基底 `9c2d5913…`。
