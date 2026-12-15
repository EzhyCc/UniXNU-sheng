# EZHY-005：P1 基线 vs hybrid 性能对比 / GPU 参数启用核对

- 负责人：WorkBuddy
- 日期：2026-12-15 23:55 – 2026-12-16 00:10 +08:00
- 任务来源：`docs/PR183_HANDOFF.md` 第 6 节（DSH → WorkBuddy），用户当轮指派
- 输出目录：`work/P1/gpu-perf/`（独立，不与 `1tb/`、`thermal/`、`wifi/`、`memory16/`、`upstream366/` 交叉）
- 本轮性质：**离线核对 + 协议设计**。未刷机、未改分区、未改镜像、未修改代码。
- 设备侧采集：本轮 SSH 被安全策略拦截（见第 6 节），测量命令已备好待用户执行。

---

## 1. 现场状态更正（重要，先读）

`docs/PR183_HANDOFF.md`（23:53）写「hybrid 镜像尚未刷入、尚未真机测试」。**该陈述在其写下 2 分钟后即失效**：

| 时间（+08:00） | 动作 | 证据 |
|---|---|---|
| 23:53 | DSH 写 PR183_HANDOFF / HANDOFF，称 hybrid 未刷 | `docs/PR183_HANDOFF.md`、`docs/HANDOFF.md` |
| 23:55–23:56 | hybrid 刷入 `boot_a` 并重启 | `C:\SGL\kshimc-build\flash-pr183-hybrid.log`（128672 KB = 131,760,128 B，与 hybrid 镜像一致；写入 + reboot OKAY） |
| 23:55 | 用户报告：**重复停留在 UniXNU 菜单，未进入 macOS**；hybrid 首启验证未通过 | `work/P1/1tb/PROGRESS.md` 23:55 条目 |
| 00:02 (12-16) | **已回退** `boot_a-kShimC-android-macos-fastmenu.img`（137868 KB = 141,176,832 B，SHA `7e68…`）并重启 | `C:\SGL\kshimc-build\flash-rollback-fastmenu.log` |

结论：

1. **hybrid 已不是"未刷写"状态**，而是「已刷写、首启失败、已回退」。
2. 设备最后已知应回到 P1 fastmenu 镜像（DSH 执行的回退）。本会话未查询设备，不对其当前真机状态下结论。
3. **P1 vs hybrid 的真机 A/B 被首启失败阻塞**：hybrid 进不了 macOS，就测不了它的 WindowServer/GPU。对比协议保留在 `COMPARE_PROTOCOL.md`，但必须先解决 hybrid 启动。
4. 失败现象是「停在 UniXNU 内层菜单」，发生在进入 macOS 之前或 XNU 极早期，**尚无 panic/日志证据**。GPU IFPC/LLCC/DCVS 代码在 XNU 起来后才由 `sheng_gpu_power_probe` 执行，**不一定**是首启失败原因；但 hybrid 相对 P1 的内核差异（PR 合并 + stub）仍是首要怀疑面。归因见第 5 节 H6。

---

## 2. gpu-ifpc / gpu-llcc / gpu-dcvs 实际启用情况（核心交付）

上游核对按 AGENTS.md 第三章四源执行；GPU 头文件与 `GpuPowerProbe.cpp` 取自四源之一
`https://github.com/UniXNU/UniXNU-sheng` 的 PR #183 head **`48e6ba416af2d021382d8c204934b820061244f1`**
（分支 `feat/sheng-standby-psci-ifpc-gpu-tuning`，只读 raw 拉取，已存档于本目录）。

### 2.1 三参数门控与默认值（PR head 源码级）

| 参数 | 解析位置（`GpuPowerProbe.cpp` @48e6ba4） | 代码默认 | 含义 |
|---|---|---|---|
| `gpu-ifpc` | L2887–2893：`gIfpcWanted = bootArg(kArgGpuIfpc, 0) != 0` | **0（关）** | A740 Inter-Frame Power Collapse。opt-in。还要求 `gpu-preempt≠0`（默认 2=开）且 `gpu-perf≠1`；`gpu-ifpc-load-keepalive` 默认 1 |
| `gpu-llcc` | L1916–1917：`bootArg(kArgGpuLlcc, 1)`；注释 L1858「default ON；`gpu-llcc=0` rollback disables all LLCC/GBIF writes」 | **1（开）** | LLCC SCID 9 GPU 3096 KiB + SCID 11 HTW 512 KiB + GBIF_SCACHE_CNTL0/1 |
| `gpu-dcvs` | L2197：`if (bootArg("gpu-dcvs", 0)) startGpuDcvs();` | **0（关）** | GPU 频率 governor；opt-in |

相关旋钮（均仅在 `gpu-dcvs=1` 时生效）：`gpu-dcvs-min`（默认 3 = 348 MHz）、`gpu-dcvs-active-min`（**代码传 3**，但 `GpuDcvsPolicy.h` 注释写 default 6/550 MHz——注释与调用不一致，以代码 `bootArg("gpu-dcvs-active-min", 3)` 为准）、`gpu-dcvs-idle-ms`（400）、`gpu-dcvs-span`（3）、`gpu-dcvs-boost-ms`（1000）、`gpu-dcvs-hid-boost`（1）、`gpu-dcvs-display-wake`（1=desktop）、`gpu-dcvs-max-c`（95）、`gpu-dcvs-hyst-c`（5）、`gpu-dcvs-cpuss-cap`（0）。

旁路参数：`gpu-acd` 默认 0；`gpu-metal` 默认 0（=1 才 `publishMetal()`）；`gpu-owned-coherent` 由 `PE_parse_boot_argn` 读取（见 2.3）；`gpu-bundle-system` **必须为 0**（见 2.4）。

### 2.2 内核命令行实际值（board.toml → unixnu.toml → 封印内核）

`C:\SGL\p1-board.toml` 与 `C:\SGL\pr183-board.toml` 的 `["payload"].kernel_args` **完全相同**（diff 无此段差异），关键 GPU 项：

```
… cpufreq=4 gpu-power=9 gpu-metal=1 fb-gpu=1 fb-bgra=1 dpu-scanout=2
  no-lc=1 vsync=120 vsync-fixed=1 gpu-dcvs=1 disable-watchdogd=1 lite=1 gpu-addon=1 usb=1 appsync=1
```

- **`gpu-dcvs=1` 显式在命令行** → 即使代码默认 0，**P1 与 hybrid 的 DCVS governor 都是开的**。
- **`gpu-ifpc` 不在命令行** → hybrid 中取默认 0 → **IFPC 关**。
- **`gpu-llcc` 不在命令行** → hybrid 中取默认 1 → **LLCC 开**。
- 打包链：`package_pr183_hybrid.py` 从 `p1-acm-test.fat` 的 `unixnu.toml` entry `xnu.args` 取参数，`seal-source-crypto-kernel.py --kernel-args` 封入内核（命令行优先于 `PE_builtin_boot_args`）。hybrid 沿用 P1 的 `p1-acm-test.fat`（PR183_HANDOFF §3），故参数集与 P1 一致。

### 2.3 P1 基线 vs hybrid 的 GPU 运行时差异（同参数下）

| 机制 | P1 基线（当前设备） | hybrid（PR 代码编入） | 备注 |
|---|---|---|---|
| DCVS governor | 开（`gpu-dcvs=1`），P1 版 `GpuPowerProbe.cpp` | 开，PR 版 `GpuPowerProbe.cpp`+`GpuDcvsPolicy.h`（display-wake、bright-save、热降级、`active_floor` 逻辑） | **两边都开**，策略实现不同 |
| IFPC | **代码不存在** | 代码存在但 `gpu-ifpc` 未设 → **关** | 现网 A/B 中 IFPC 不是变量；要测必须显式 `gpu-ifpc=1` |
| LLCC/GBIF | **代码不存在**（Kuriyama 侧证：`GpuPowerProbe.cpp` 无 `gpu-llcc` 路径） | 代码存在且默认 **开** | **hybrid 唯一默认改变的 GPU 行为** |
| gpu-owned-coherent | **命令行缺失**（`p1-board.toml` 三条 `kernel_args` 均无此项）→ 解析默认 **0**（L2065：`owned = 0` 未被覆盖） | 同左（`pr183-board.toml` 同缺，PR L2065） | **已核**：P1/hybrid 均为 0/缺失；开发配置 `work/mi6spro/configs/unixnu.toml` 显式 `gpu-owned-coherent=1`，与实机参数集不一致 |
| Metal 发布 | `gpu-metal=1` 在命令行 | 同 | 两边都应 publish Metal |
| 显示待机 | 无 | `ShengDisplayStandby`/`ShengPanelPower` 编入 | 可能影响 WindowServer/面板功耗 |

**P1 的 `PE_builtin_boot_args` 全文未在主机落盘**（VM `device-hm/package/BootWatchdogPolicy.c`）。已知：
- PR 原版（`C:\SGL\pr183-BootWatchdogPolicy.c`）含 `gpu-owned-coherent=1 gpu-bundle-system=1`，其中 **`gpu-bundle-system=1` 是官方 main 遗留、会杀死 Metal**（见 2.4）。
- hybrid **保留 P1 版** BootWatchdogPolicy（merge SKIP 列表），PR183_HANDOFF 记载其为「无 `gpu-bundle-system=1`、保留 `vmm-hide`/`ReportMemoryException`/`platform-sleep=1`/`gop-timed-present=1`」。
- 本地 Kuriyama 副本的内置行很短且**无 `gpu-owned-coherent`**。**命令行侧已核**：`p1-board.toml`/`pr183-board.toml` 的 `kernel_args` 与 `work/P1/candidate/unixnu.toml` 均**不含** `gpu-owned-coherent`，故除非 P1 版 `PE_builtin_boot_args` 另有补充，实际值为默认 0。开发配置 `work/mi6spro/configs/unixnu.toml` 显式带 `gpu-owned-coherent=1`，说明预期值本应为 1——**P1/hybrid 参数集与开发预期不一致**。剩余核对项：真机 `sysctl -n kern.bootargs` 二阶确认（若为 0/缺失，Turnip 无 HOST_CACHED 类型会拒绝出设备，与卡顿/合成失败直接相关，PR 注释原文；A4 单变量实验）。

### 2.4 gpu-bundle-system 防护（不变）

`docs/FAILED_ATTEMPTS.md` 已记录：`gpu-bundle-system=1` → IOGPU trusted-bundle 拒绝 → `/Library/GPUBundles` 变空 → WindowServer 无 Metal 设备 → `WSSystemCanCompositeWithMetal` 中止。
**结论保持关闭（=0/不出现）。** hybrid 用 P1 BootWatchdogPolicy 规避了 PR 原版的 `=1`。若 A/B 中 WindowServer 无 Metal，先查此项，而不是调 IFPC/DCVS。

---

## 3. 证据与来源清单（可复查）

| 项 | 路径 |
|---|---|
| PR head 三头文件 + GpuPowerProbe | `work/P1/gpu-perf/GpuIfpc-48e6ba4.h`、`GpuLlcc-48e6ba4.h`、`GpuDcvsPolicy-48e6ba4.h`、`GpuPowerProbe-48e6ba4.cpp`（2990 行） |
| P1 侧证（无 LLCC/IFPC 实现） | `C:\SGL\refs\Kuriyama-UniXNU-sheng\package\GpuPowerProbe.cpp`（2307 行，仅注释提及 IFPC off） |
| 命令行参数源 | `C:\SGL\p1-board.toml`、`C:\SGL\pr183-board.toml` `["payload"].kernel_args` |
| 打包/封印链 | `C:\SGL\package_pr183_hybrid.py`、`C:\SGL\prepare_pr183_kernel.py`、`C:\SGL\merge_pr183_p1base.py` |
| PR 原版 boot 策略 | `C:\SGL\pr183-BootWatchdogPolicy.c`（含 gpu-bundle-system=1，**勿用**） |
| 刷写/回退日志 | `C:\SGL\kshimc-build\flash-pr183-hybrid.log`、`flash-rollback-fastmenu.log` |
| hybrid 产物 | `boot_a-kShimC-android-macos-pr183-hybrid.img` SHA `ff929286…6b3c0`；sealed kernel SHA `c34769e2…27a0f` |
| 四源上游 | AGENTS.md 第三章：UniXNU/UniXNU-sheng(+actions)、meqinxi-hub/mi6spro、UniXNU/UniXNU |

内核被 `seal-source-crypto-kernel.py` 封印，`strings` 抽不出 boot-arg 字符串；参数以 board.toml + 打包脚本 + 源码默认值三方交叉为准。

---

## 4. 系统设置卡顿：归因假设（按可测性排序）

现状：macOS 27.3 Beta 下「系统设置页面都卡」（PR183_HANDOFF §1）。GPU 基础栈已通（AGXAccelerator / NativeAdrenoMetal / WindowServer AGXDeviceUserClient，19:00 ioreg 记录）。

| ID | 假设 | 依据 | 判别测量 |
|---|---|---|---|
| **H1** | **DCVS 把 GPU 压太低**：System Settings 滚动主要由 WindowServer 合成；PR 策略里 `sheng_gpu_dcvs_apply_bright_save` 在「仅 WindowServer 渲染 + 桌面亮屏 + PM_AUTO」时把 floor 降到 L1(220 MHz)，`busy_active` 未置位时 `min_active=floor` 而非 `active_floor`（`GpuDcvsPolicy.h` L220–273） | 策略源码明确；与「设置页都卡、桌面尚可」形态吻合 | 对比滚动设置页时 GPU 频率/占用（powermetrics）；A/B `gpu-dcvs=0`（锁 boot vote）或 `gpu-dcvs-min=5` |
| **H2** | **LLCC 未配置导致 GPU 缓存抖动**（P1 无 LLCC 代码） | P1 缺 LLCC 激活；hybrid 默认开 | hybrid 若能启动后 A/B `gpu-llcc=0/1`；对 Settings 滚动帧时间 |
| H3 | `gpu-owned-coherent` 未开（**配置层已证：P1/hybrid 命令行均缺失 → 默认 0**）→ Turnip 缺 HOST_CACHED → Metal 设备降级/慢 | PR 注释 L65–68；`p1-board.toml`/`pr183-board.toml`/`candidate/unixnu.toml` 均无此项，而 `mi6spro/configs/unixnu.toml` 显式 =1 | 真机 `sysctl -n kern.bootargs` 二阶确认；A4 加 `gpu-owned-coherent=1` 单变量 |
| H4 | CPU 侧：`cpufreq-boost=1` 但热限/调度（EZHY-004 范围） | thermal 记录 | 滚动时 CPU 频率/温度（powermetrics、thermal） |
| H5 | WindowServer/显示待机路径（hybrid 新代码）反复挂起/恢复 | `ShengDisplayStandby` 新增 | log show WindowServer/display；A/B 显示待机 |
| **H6** | **hybrid 首启失败本身**（停 UniXNU 菜单）与 PR 合并/stub/GPU bringup 相关 | 23:55 实测失败，无日志 | 先抓失败前屏幕/verbose；在 GPU probe 之前还是之后 |

**注意**：IFPC 默认关，当前 P1 与 hybrid 在 IFPC 上行为一致（都不启用），**H1/H2 优先于 IFPC**。不要一上来就测 `gpu-ifpc=1`。

---

## 5. 最小 A/B 参数建议（hybrid 能启动后）

在不重刷镜像的前提下（若 unixnu.toml/菜单支持运行期改 boot-args 由 DSH 确认；否则需重打包）：

| 序 | 目的 | 参数 | 预期 |
|---|---|---|---|
| A0 | 基线 | 全默认（gpu-dcvs=1, gpu-llcc=1, gpu-ifpc=0） | 当前 hybrid 预期行为 |
| A1 | 验 H1 | `gpu-dcvs=0` | 频率锁 boot vote；设置页若变流畅 → DCVS 策略问题 |
| A2 | 收紧 H1 | `gpu-dcvs-min=5 gpu-dcvs-active-min=6` | 抬 floor/active floor；对比 A0 |
| A3 | 验 H2 | `gpu-llcc=0` | 关 LLCC 回退；若变差 → LLCC 有益，保持开 |
| A4 | 验 H3 | `gpu-owned-coherent=1`（若当前为 0） | Metal 缓存路径完整 |
| A5 | 验 IFPC（可选） | `gpu-ifpc=1` | 仅 A0 流畅后做；测功耗/帧时间，不作为卡顿首选 |

每次只改一项，记录 `kern.bootargs` 全文 + Settings 滚动主观分 + powermetrics 采样。

---

## 6. 本轮边界与失败尝试

- **SSH 采集失败**：`C:\SGL\mac_ssh.py` 运行被安全策略拦截（另本机 Python 缺 `paramiko`）。按规则不重试、不用等价替代。设备测量改为用户执行 `DEVICE_MEASURE_PLAN.md`。
- 未刷机、未擦除、未切槽、未改分区、未改任何镜像/代码/VM 工作区。
- 未访问 WSL 内他人工作区。未创建远程仓库/推送。
- 内核 strings 失败属预期（source-crypto 封印），非故障。

## 7. 下一步

1. **DSH / 用户**：hybrid 卡 UniXNU 菜单的失败证据（选 Boot 后的屏幕录像/panic 行）——这是 A/B 的前置。
2. **用户**：在回退后的 P1 上跑 `DEVICE_MEASURE_PLAN.md`（只读命令），回传输出 → 补全基线。
3. **用户/DSH**：确认真机 `kern.bootargs` 中 `gpu-owned-coherent`、`gpu-bundle-system` 实际值（H3/H4 防护）。
4. hybrid 能进 macOS 后按 `COMPARE_PROTOCOL.md` 做 A/B。
