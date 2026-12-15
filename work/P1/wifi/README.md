# EZHY-003 Wi-Fi 慢：离线对照与测量方案

- 负责人：本会话接入 agent（自主 ezhy 代号待用户指定）
- 状态：TODO → CLAIMED（离线分析阶段；未改核心源码、未刷写设备）
- 开始时间：2026-12-15（Asia/Shanghai）
- 优先级：P1
- 设备代号：`sheng`（小米 Pad 6S Pro 12.4，WCN7850 / SM8550）
- 任务边界：本轮只做本地证据梳理、公开上游只读对照和实机只读测量清单；不移植补丁、不重建镜像、不执行任何 fastboot/adb 写入、不改分区。

## 1. 问题陈述

用户主观反馈“Wi-Fi 可用但网速慢”。截至本轮，本地共享目录中**没有任何**可核验的实机无线链路数据：无协商 PHY/带宽、无 RSSI、无上下行吞吐、无休眠恢复后重连记录。现有“通过”结论全部是主机侧模型测试，不能证明实机链路性能。

因此本轮不做根因结论，先把证据缺口补齐，并把可对照的上游改动列清。

## 2. 本地已核验证据（只读）

### 2.1 启动参数与打包配置（本地文件可核对）

- `work/P1/vm-results/board.toml`（macos-27.3-26C5035r 覆盖段）：
  - `kernel_args` 含 `wifi=5`、`ethernet=1`、`bluetooth=1`；未在该段见到 `awdl=1`。
  - `[payload.runtime]`：`wifi_tool = scripts/build-wifi-userspace.py`、`wifi_target = macos27`、`wifi_bin_prefix = bin`；`wifi_launchd_cache` 在 macOS override 的 `remove` 列表中（第 357 行）。
- `work/mi6spro/configs/unixnu.toml`（上游参考副本，非本机在用配置）：参数含 `wifi=5`、`awdl=1`、`ethernet=1`、`bluetooth=1`。
- `work/P1/kernel.json`：fileset 含 `IO80211Family`、`IOSkywalkFamily`、`IONetworkingFamily`、`mDNSOffloadUserClient`；内核 markers 含 `Ath12k = true`。
- `work/P1/vm-results/wifi.log`：内核构建目标清单，`drivers/.../ath12k-wifi/` 下参与编译的对象包括：
  - `nw_*`：`nw_cfg80211_os/native/control/encoding`、`nw_pci`、`nw_mhi`、`nw_qrtr`、`nw_qrtr_mhi`、`nw_awdl_proto`、`nw_awdl_bridge`、`nw_fils`、`nw_net`、`nw_netdev`、`nw_rfkill`、`nw_wifi` 等；
  - `mac80211_*`、`cfg80211_*`；
  - `mhi_hook/init/main/pm/boot`；
  - `ath12k_*`（ce/core/dbring/dp/dp_htt/dp_mon/dp_peer/dp_rx/dp_tx/fw/hal/htc/mac/mhi/p2p/pci/peer/qmi/reg/wmi）；
  - `w7_*`，HAL 含 `w7_hal_wcn7850`、`w7_hal_qcn9274`、`w7_hal_qcc2072`。
  - 该日志是**编译对象清单**，不是运行时吞吐或链路日志。

### 2.2 主机侧测试结论（不等于实机）

| 测试 | 证据 | 结论 |
|---|---|---|
| wifi link（PHY mode、信道带宽、38 个支持信道） | `work/P1/logs/check-wifi-link-host.log` | PASS |
| wifi scan | `work/P1/logs/check-wifi-scan-host.log`（58 项） | PASS |
| wifi scan policy | `work/P1/logs/check-wifi-scan-policy-host.log`（99 项） | PASS |
| wifi scan result | `work/P1/logs/check-wifi-scan-result-host.log`（19 项） | PASS |
| 汇总 | `work/P1/recheck.3VJHQC/status.txt` | 19/19 PASS（含上述 4 项） |

历史记录：`work/P1/recheck.Sz4l5Y/status.txt` 中 `check-wifi-link-host` 曾 FAIL，其余三项 PASS；`work/P1/results.txt` 为早期计数（wifi 四项为 0）。主机测试覆盖的是驱动模型、扫描策略与结果解析，不覆盖射频协商、吞吐、省电状态或休眠恢复。

### 2.3 实机只读记录中的无线信息

- `work/P1/dsh-device-readonly-20261214.txt`：仅记录菜单栏 Wi-Fi 在线、主机名 `Darwin <TABLET_LAN_IP>`；无速率、信号、信道、PHY 模式。
- `work/P1/dsh-about-20261214.jpg`：菜单栏 Wi-Fi 图标可见；无无线详情。
- 结论：**当前没有“慢”的量化基线**，无法区分是射频/固件、省电策略、数据路径、驱动还是路由器侧问题。

## 3. 公开上游只读对照（2026-12-15 核对）

核对方式：`git ls-remote` + 临时浅克隆到系统 TEMP（`%TEMP%\ezhy-wifi-upstream`），未写入项目目录，未推送。本地 WSL 源码工作区本轮从 Windows 不可访问，内容级 diff 以临时上游树与共享文档记录为依据；逐行差异待接入 WSL 源码后复核。

### 3.1 引用基线

| 来源 | 本轮 HEAD | 与 `docs/UPSTREAM.md` 2026-12-14 基线 |
|---|---|---|
| UniXNU 官方 `main` | `46e733132a52b16fb92f12802cfbe244814e6f2b` | 无变化 |
| UniXNU-sheng 官方 `main` | `639d6a008625ea9c47c5f1f59cc43bbc1641c5fb`（PR #178 后） | 无变化 |
| meqinxi-hub/mi6spro `main` | `0647e291fc4c1bc2b7cb28d8d171ec66629d3bbd` | 无变化 |
| zus12873 fork `huanmeng/main`（本地设备仓库对应线） | `25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116` | 无变化 |
| zus12873 `feat/sheng-standby-psci-ifpc-gpu-tuning`（PR #183 源分支） | `48e6ba416af2d021382d8c204934b820061244f1` | 无变化 |
| zus12873 `feat/wifi-awdl-perf` | `b25f6fa3c3771a291babf80359198a239b0a7e55` | 无变化 |

自 2026-12-14 20:58 基线以来，四个指定来源的 main 与上述分支均无新推送。

### 3.2 本地 huanmeng 线 → 官方 main 的无线相关文件差异（树对比）

范围：`package/`、`drivers/Ath12kWifi`、`firmware/wcn7850`、`scripts/`、`patches/`、`reports/`。

| 文件 | 差异轮廓（huanmeng `25d8b33` → official `639d6a0`） | 初步分类 |
|---|---|---|
| `package/WifiNet.cpp` | 56 行；`gPowerSaveMode` 枚举注释由 `0 disabled / 1 802.11 PS / 2 vendor max PS / … / 7 max throughput` 收敛为 `0 off / 1 fast PS / 2 max PS`；信道填充改为内联、去掉 `bw_code` 入参；BSSID_CHANGED 事件长度/原因注释 | 待对照：省电模式枚举与链路状态是否影响吞吐；带宽码传递是否被本地分叉保留 |
| `package/WifiAwdlCore.h` | 37 行；官方 main 内联 `sheng_wifi_channel_number/flags`，注释说明与 `WifiLink.h` 位定义兼容 | D：本地已有同类实现，需文件级确认 |
| `package/WifiFirmware.c` | 3 行；允许文件名增加 `m3.bin`、`board-2.bin`（本地仅 `board.bin`/`join.txt`） | B：固件清单对齐，需核对本机实际加载的固件 |
| `firmware/wcn7850/manifest.json` | 20 行；官方 main 直接标注“匹配本机 WFW1 固件，2026-11-04 只读 SHA 核对”；本地线保留 `bdf_derivation`（由 `sheng_wifi_bdf.py` 从 linux-firmware 派生 board/board-2） | 待核对：BDF/固件不匹配是速率上不去的常见诱因，需实机核对固件身份 |
| `scripts/build-wifi-userspace.py` | 22 行；本地线含派生 BDF 校验/缓存逻辑，官方 main 改为直接使用核对过的固件 | 同上 |
| `package/WifiLink.h` | 本地有（85 行），官方 main 已移除（树对比 93 行删除） | 本地分叉扩展，保留；不随官方 main 删除 |
| `package/tests/wifi_link_host.c`、`scripts/check-wifi-link-host.py` | 本地有，官方 main 移除 | 本地主机测试保留 |
| `scripts/sheng_wifi_bdf.py` | 本地有（34 行），官方 main 移除 | 本地 BDF 派生工具，待评估是否仍需要 |
| `drivers/Ath12kWifi` | 2 行 | 待逐文件核对 |
| `package/ShengEthernet.cpp` | 6 行（`ethernet=1` 链路） | 旁线，本轮不展开 |

### 3.3 尚未合入、仅跟踪的上游

- **PR #183 源分支 `48e6ba4`**：含 WCN7850 PCIe ASPM L1、Wi-Fi radio off / MHI M3 等省电改动；52 文件、约 1.14 万行，未合入主线，近期 Actions 仅文档工作流成功。省电与吞吐存在权衡可能，方向上与“慢”相关，但改动过大且无真机证据，**只跟踪，不合并、不回移**。
- **`feat/wifi-awdl-perf` `b25f6fa`**：AWDL 性能方向；文件清单与官方 main 高度重叠（`WifiAwdlCore.h` 2151、`WifiNet.cpp` 1233），未合入。
- **PR #178 `639d6a0`**：AWDL/AirDrop、Wi-Fi 日志导出与数据路径优化，已合入官方 main；本地 huanmeng 线尚未包含其全部演进，按 D 类先做文件级对照，不盲目 merge。

## 4. 当前假设（均未验证，禁止当作结论）

1. 链路停留在省电 PS 模式而非吞吐模式，导致上下行偏低——需读取实机电源管理/链路状态验证。
2. WCN7850 固件或 BDF 与本机射频配置不完全匹配，限制了可用带宽/速率——需核对实机固件身份与 manifest。
3. 信道带宽（HE/VHT 带宽码）协商未到最宽，或 5 GHz/2.4 GHz 频段选择不利——需读取实机信道与带宽。
4. 休眠/唤醒后链路未恢复到满速，或 AWDL/后台流量挤占——需对照睡眠前后与 `awdl0` 状态。
5. 路由器侧信号、频段或限速问题——需同热点另一台设备对照排除。

## 5. 下一步：实机只读采集（需用户在平板 macOS 终端执行）

脚本：`measure-wifi-readonly.sh`（本目录）。全部为只读命令，不修改系统配置、不切换网络、不写入分区。采集后把输出回传，归档到 `work/P1/wifi/device-readonly-<日期>/`。

采集目标：
- 接口与地址、当前 SSID/BSSID、频段、信道、带宽、PHY 模式、RSSI/噪声；
- `netstat` 链路计数与 TCP 重传统计；
- `networkQuality` 上下行与响应度（同热点用另一台设备做对照）；
- `awdl0` 是否存在及状态；
- 睡眠/唤醒前后链路状态；
- 无线相关系统日志片段。

拿到基线后再回到第 3 节的文件做定向源码对照，决定是否需要最小补丁；任何镜像重建或上机都另行申请当轮授权。

## 6. 与 Codex / DSH 的文件与任务边界

- DSH 已占用：EZHY-001（#366 strip-debug）、EZHY-002（16 GB 内存 / 1 TB 存储）。本任务不修改内存、存储、UEFI、打包脚本基线。
- Codex 已完成：P1 VM 内核构建与 P1-01 Chip48 打包。本任务不重建内核、不重打包 vendor_boot。
- 本轮预计触碰的文件：仅本目录新增报告/脚本；`docs/TASKS.md`、`docs/HANDOFF.md` 的状态登记。不修改 `work/mi6spro/` 参考副本、不改 board.toml/内核参数、不动设备。
- 潜在重叠点：`package/WifiNet.cpp`、`WifiAwdlCore.h`、`WifiFirmware.c`、固件 manifest 与 `build-wifi-userspace.py` 位于 WSL 源码工作区，本轮未访问；后续若进入源码修改，先与 DSH/Codex 核对该工作区未提交改动（已知 `board.toml`、`BootLog.c`、`BootReset.c` 及 6 个未跟踪补丁），避免覆盖。

## 7. 证据边界与未验证项

- 本地完整设备源码在 WSL `/root/sheng/...`，Windows 共享目录仅存产物、日志与 `work/mi6spro` 参考副本；第 3.2 节文件行为树轮廓对比，不是逐行代码审查。
- 主机测试 PASS 不代表实机驱动可用、吞吐达标或续航正常。
- 未执行设备命令，未取得实机无线数据；本报告不含任何“Wi-Fi 已修复/已达标”结论。
