# EZHY-004 温控/充电离线分析与上游核对

开发者：WorkBuddy（小米 Pad 6S Pro 双系统项目协作开发）
日期：2026-12-15 12:15 +08:00
任务：温控/充电持续运行（TASKS.md P1，原 TODO/未认领）
性质：**离线分析 + 只读上游核对**。未修改任何代码、镜像、分区，未操作设备。

## 1. 本地证据核对（实际执行的检查）

### 1.1 主机侧模型测试

- `work/P1/recheck.3VJHQC/status.txt`：19/19 PASS，其中温控/充电相关 5 项：
  `check-thermal-level-host`、`check-thermal-policy-host`、`check-battery-host`、
  `check-power-policy-host`、`check-sheng-sleep-host` 均 PASS。
- 这是**主机侧驱动模型测试**，不证明真机温度、充电电流、续航或重启后行为。
- 旧记录 `work/P1/results.txt` 中上述多项曾为退出码 1；早期日志
  `work/P1/logs/check-battery-host.log`、`check-power-policy-host.log`、`check-sheng-sleep-host.log`
  显示 `ShengPowerPolicy.h:71-74` 的 `weak_import` 属性被 clang 忽略导致编译失败，
  后由 recheck 轮次修复。该差异只说明主机测试曾经历修复，不影响当前 PASS 结论。
- `work/P1/logs/check-thermal-level-host.log` 通过但 LeakSanitizer 报 8 字节泄漏
  （`ThermalLevel.cpp:313 sheng_thermal_level_probe`）：主机侧已知小问题，不影响功能结论，
  记录备查。

### 1.2 代码符号线索（来自主机测试日志引用的源路径）

`/root/sheng/device-hm/package/ShengPowerPolicy.h` 暴露以下符号（见编译错误日志）：

| 符号 | 含义推断 |
|---|---|
| `sheng_power_mode` | 电源模式（实机 `kern.unixnu_power_mode=1` 已知） |
| `sheng_pm_settings_mask` | 电源设置位掩码 |
| `sheng_charge_limit_pct` | **充电限流百分比**——"保留安全限流"的落点 |
| `sheng_kb_backlight_level` | 键盘背光等级 |

**限制**：本轮 WSL 访问被沙箱拒绝，未能直接读取 `/root/sheng/device-hm` 源码核对实现细节。
上述符号名与文件路径来自 `work/P1/logs/` 编译日志，属可核验证据；其实现行为未验证。

### 1.3 实机已有反馈（来自共享文档，非本轮复测）

- 充电曾达到 100%；低功耗及降低远程编码负载后温度下降、充电恢复。
- `kern.unixnu_power_mode=1`，一次记录电池 98% charged、AC 供电。
- **缺失**：空闲/负载温度曲线、充电电流与 0→100% 时长、续航、边充边用、重启后模式保持。

## 2. 上游核对（严格按 AGENTS.md 第三章四个指定来源，只读）

### 2.1 sheng Actions — <https://github.com/UniXNU/UniXNU-sheng/actions>

- 近期成功运行几乎都是 **Device documentation**（文档工作流）：12-14 PR #183 分支、
  12-12 main（`639d6a0`）均成功；**未见内核打包/编译成功证据**。
- PR #184 `codex/fix-sheng-macos-wifi-source`（12-11）文档工作流 failed：属 Wi-Fi 范围，
  本任务不碰，仅登记。
- 结论与 `docs/UPSTREAM.md` 一致：文档 CI 成功 ≠ 内核构建成功 ≠ 真机验证。

### 2.2 幻梦 UniXNU-sheng — <https://github.com/UniXNU/UniXNU-sheng>

温控/充电直接相关的合入提交（**12 月 7 日 PR #177 `mc120-thermal-sched-r12`** 及周边）：

| 提交 | 内容 | 分类 |
|---|---|---|
| `632d260` / `a80e1e7` | GpuPowerProbe、ThermalPolicy、Prime 调度证据与 **R12 默认值对齐** | B：需适配评估 |
| `0f70a23` | `boostAdmitted` 先于 `d2MultiGoldRailBlock`，保证 thermal latch 总是更新 | B |
| `db33697` | 热/LMh 压力下 Prime 保护的 d1 协同降频 | B |
| `541b316` | Prime 角色抢占 UAF 修复、`SCHED_STIR_POT` 唤醒、thermal snapshot 保留 | B |
| `db44dde` | ACK 对齐的 thermal/cpufreq/GPU DCVS 解封顶 + 3+4+1 Prime X3 调度 | B/G |
| PR #171 `6e26fe4` | **feat/sheng-multisource-thermal** 已合入（多源温度） | B：先做文件级对照 |
| `43cd7a8`（12-04 PR #172） | gated dynamic CPU boost 与 **ACV BCM voting**（BCM＝电池/充电管理投票） | B：充电路径强相关 |

判断：以上是温控/充电任务的**直接上游增量**，但本地 WSL `device-hm` 与官方 main 已分叉
（官方独有 71、本地独有 247 提交，且本地有未提交修改）。**禁止盲目 merge/pull**；
下一步是逐文件对照 `ThermalLevel.*`、`ThermalPolicy.*`、`ShengPowerPolicy.*` 与上述提交差异。

### 2.3 群友-不知 mi6spro — <https://github.com/meqinxi-hub/mi6spro>（`0647e29`）

两条与本任务直接相关的结论：

1. **温控策略选择**：README 明确"温控遵循上游 R12 默认曲线（CPU 90/95/110 °C，GPU 85/90/110 °C）
   以保障满血性能，不再提前软件降频"。
   但本地 `work/mi6spro/patches/UniXNU-sheng/0002-thermal-level-tighter-curve.patch`
   把 trip 点收紧到 CPU 82/88/93、GPU 78/84/90 ——该补丁**不在其 README 的默认补丁树内**
   （README 目录树中 `UniXNU-sheng/` 仅有 `0001-bootreset`），属备选而非其默认链路。
   → 不得默认套用收紧曲线；若采用须以本机实测温度数据为依据（DECISIONS 证据优先级）。
2. **发热根因候选**：`0003-xnu-armv8-crypto-isar0.patch` 指出 `FEAT_AES=0/PMULL=0/SHA1=0/SHA256=0`
   时 Chrome/Electron/OpenSSL/SSH 全部回退纯软件加解密并**显著发热**。
   → 见下文待验证假设 H1。

另：`platform-sleep=1` + 自动息屏/休眠、`0001-bootreset-clear-bootloader-on-clean-restart.patch`
属电源管理周边，与本任务相关但归 PR #183 电源路线跟踪。

### 2.4 UniXNU 官方 — <https://github.com/UniXNU/UniXNU>

- `0f60ea2`（12-02）docs(power)：thermal 与 **shared BCM ownership** 行为同步——
  印证 BCM 是温控/充电共享组件。
- `5417e63`（11-30）feat(power)：CPU snapshot ABI 输入跟踪、gated turbo 文档。
- `0ae5817`/`0652072`（12-07 PR #353）：SM8550 调度/DVFS/thermal 启动参数文档。
- 分类 B/G：文档与 ABI 对齐类改动，先做文件级对照再决定是否吸收。

## 3. 待验证假设（全部未经验证，禁止当作结论）

| 假设 | 依据 | 验证方式 |
|---|---|---|
| H1：内核未暴露 ARMv8 硬件加密 → 软件回退发热，影响温控/充电体验 | mi6spro README 第 7 条 + 其 `0003-xnu-armv8-crypto-isar0.patch` | 实机 `sysctl` 检查 `hw.optional.arm.FEAT_AES/PMULL/SHA1/SHA256`；`openssl speed -evp aes-128-cbc` 吞吐对照 |
| H2：PR #177 multisource-thermal + R12 对齐优于当前本地温控实现 | 12-07 合入记录 | 逐文件 diff 后离线构建 + 主机测试回归，再谈上机 |
| H3：PR #183 电源调优（display standby/PSCI/ASPM）影响续航温控 | PR 标题含 power tuning | 只跟踪，不合并（AGENTS.md：改动过大） |

## 4. 产出与下一步

- 本目录：`REPORT.md`（本文件）、`DEVICE_TEST_PLAN.md`（真机只读测量清单）。
- 真机测量需设备可用（当前设备记录停在 Fastboot / 1TB 安装中途，见 `work/P1/1tb/PROGRESS.md`）
  且由用户执行或当轮授权；全部为只读命令，不刷写任何分区。
- 温控 trip 点、`sheng_charge_limit_pct` 等安全限流**先测后调**，基线测量前不改参数。
- 与 DSH（16GB/1TB/strip-debug）、豆包（Wi-Fi）无文件交集；本任务只写
  `work/P1/thermal/` 与共享文档中的温控行。
