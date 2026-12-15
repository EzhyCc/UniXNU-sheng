# WorkBuddy 协同开发记录

## 2026-12-15 12:25 EZHY-004 温控/充电：离线分析与上游核对

- 开发者：WorkBuddy；任务：EZHY-004（温控/充电持续运行）。编号曾与 EZHY-003（Wi-Fi，另一接入 agent）冲突，按 AGENTS.md 保留双方记录改号，未覆盖对方条目。
- 本轮范围：只读接入 + 离线分析 + AGENTS.md 第三章四源上游只读核对（用户强调必须细看 AGENTS.md 中的 GitHub 链接）。未修改代码/镜像/分区，未操作设备，未创建 Git 分支或提交。
- 产出：`work/P1/thermal/REPORT.md`（证据核对 + 上游增量分类 + 3 项待验证假设）、`work/P1/thermal/DEVICE_TEST_PLAN.md`（真机只读测量清单：空闲/负载/充电/重启保持）。
- 关键结论：
  - 主机侧 thermal-level/thermal-policy/battery/power-policy/sheng-sleep 五项复测 PASS，仅主机模型证据；旧 `weak_import` 编译失败已被 recheck 覆盖。
  - `ShengPowerPolicy.h` 暴露 `sheng_charge_limit_pct`（充电限流落点）等符号；实现细节因 WSL 不可访问未核对。
  - 上游温控/充电直接增量集中在 UniXNU-sheng 12-07 PR #177（thermal-sched-r12 系列）与 12-04 `43cd7a8`（ACV BCM voting）；Actions 仍只有文档工作流成功。
  - mi6spro 默认策略是保留 R12 曲线保性能；其 `0002-thermal-level-tighter-curve.patch` 不在默认树内，实测前不得套用。发热嫌疑 H1：ARMv8 硬件加密未暴露导致软件回退（mi6spro README 第 7 条 + `0003-xnu-armv8-crypto-isar0.patch`）。
- 下一步：设备可用后按 DEVICE_TEST_PLAN 收集只读数据；安全限流先测后调；吸收上游 thermal 提交前与 DSH 核对 WSL 未提交改动，独立分支 `workbuddy/EZHY-004-thermal`、独立输出目录 `work/P1/thermal/`。
- 未验证部分：全部真机温度/充电/续航数据；trip 点实现；H1/H2/H3 假设。

## 2026-12-16 00:15 EZHY-005 GPU 参数启用核对与 P1/hybrid 性能对比协议

- 开发者：WorkBuddy；任务：EZHY-005（PR #183 协作开放项：P1 基线 vs hybrid CPU/GPU/WindowServer 对比、系统设置卡顿归因、gpu-ifpc/gpu-llcc/gpu-dcvs 启用核对）。DSH 主责，本任务承担 PR183_HANDOFF §6 的 WorkBuddy 两项。
- 本轮范围：离线核对 + 协议设计。未刷机、未改分区、未改镜像/代码/VM 工作区。SSH 采集被安全策略拦截（mac_ssh.py，另缺 paramiko），按规则不重试，测量改由用户执行。
- 产出：`work/P1/gpu-perf/REPORT.md`、`DEVICE_MEASURE_PLAN.md`、`COMPARE_PROTOCOL.md` + 四个上游源码存档（GpuPowerProbe/GpuIfpc/GpuLlcc/GpuDcvsPolicy @48e6ba4）。
- 关键结论：
  - **gpu-dcvs=1** 显式在 P1/hybrid 的 `kernel_args`（p1-board.toml = pr183-board.toml 该段）→ DCVS 两边都开。
  - **gpu-ifpc** 不在命令行，代码默认 0 → hybrid IFPC 关；**gpu-llcc** 不在命令行，代码默认 1 → hybrid LLCC 开（P1 无此实现，LLCC 是 hybrid 唯一默认变化的 GPU 行为）。
  - `gpu-bundle-system=0` 防护保持；PR 原版 BootWatchdogPolicy 含 `=1`，hybrid 用 P1 版规避。
  - **状态更正**：hybrid 于 23:55 刷入后停 UniXNU 菜单未进 macOS，00:02 已回退 fastmenu（flash-pr183-hybrid.log / flash-rollback-fastmenu.log / 1tb/PROGRESS.md）。A/B 被首启失败阻塞。
  - 卡顿假设优先级 H1（DCVS bright-save 降 floor 到 220MHz）> H2（无 LLCC）> H3（gpu-owned-coherent）；IFPC 默认关不作首选变量。
- 下一步：用户跑 DEVICE_MEASURE_PLAN；DSH 抓 hybrid 失败证据；hybrid 能启动后做 B0–B6 单变量对比。
- 未验证部分：全部真机性能数据；hybrid 首启失败根因；H1–H6 假设。

### 00:30 补强（后台搜索收尾）：gpu-owned-coherent 配置层定案

- 后台全盘搜索（K5UO68）确认 gpu-ifpc/gpu-llcc/gpu-dcvs 仅出现在 board.toml / unixnu.toml 等配置，日志无额外 args 记录。
- 新核对：`p1-board.toml`/`pr183-board.toml` 三条 `kernel_args` 与 `work/P1/candidate/unixnu.toml` 均**不含** `gpu-owned-coherent` → 解析默认 **0**（GpuPowerProbe L2065）。开发配置 `work/mi6spro/configs/unixnu.toml` 显式 `gpu-owned-coherent=1`，与实机参数集不一致。
- REPORT.md 矩阵/假设 H3/待办已更新。真机 `kern.bootargs` 只作二阶确认；A4 实验（加 =1 单变量）优先级提升。
