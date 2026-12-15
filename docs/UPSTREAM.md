# 上游增量检查记录

## 2026-12-15 EZHY-003 Wi-Fi 定向复核（只读）

查询方式：`git ls-remote` + 临时浅克隆至系统 TEMP，未写入项目目录、未推送。相对 2026-12-14 20:58 基线，四个来源 main 与相关分支均无新推送：

- UniXNU `main`：`46e733132a52b16fb92f12802cfbe244814e6f2b`（无变化）
- UniXNU-sheng `main`：`639d6a008625ea9c47c5f1f59cc43bbc1641c5fb`（无变化）
- meqinxi-hub/mi6spro `main`：`0647e291fc4c1bc2b7cb28d8d171ec66629d3bbd`（无变化）
- zus12873 `huanmeng/main`：`25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116`（无变化）
- zus12873 PR #183 源分支 `feat/sheng-standby-psci-ifpc-gpu-tuning`：`48e6ba416af2d021382d8c204934b820061244f1`（无变化，未合入，G 类跟踪）
- zus12873 `feat/wifi-awdl-perf`：`b25f6fa3c3771a291babf80359198a239b0a7e55`（无变化，未合入）

无线侧树级差异（huanmeng `25d8b33` → official `639d6a0`）轮廓见 `work/P1/wifi/README.md` 第 3.2 节；本地分叉保留 `WifiLink.h`、`sheng_wifi_bdf.py` 及对应主机测试，官方 main 已移除或内联。未做逐行代码审查，未移植任何改动。

## 2026-12-14 20:58 DSH 增量复核（只读）

查询方式：`git ls-remote` 与临时裸仓库只读克隆；未修改 WSL 源码、项目镜像或设备。GitHub API 中段触发 403，后续以 git 对象和 PR refs 核对；PR 与 Actions 的概览来自触发限额前的 GitHub API 返回。

### 四个来源的当前引用

- UniXNU 官方 `main`：`46e733132a52b16fb92f12802cfbe244814e6f2b`。最近三个提交的合并时间是 2026-12-12，分别对应 PR #366、#355、#352。
- UniXNU-sheng 官方 `main`：`639d6a008625ea9c47c5f1f59cc43bbc1641c5fb`。2026-12-12 合并 PR #178。
- 群友-不知 `meqinxi-hub/mi6spro` `main`：`0647e291fc4c1bc2b7cb28d8d171ec66629d3bbd`，最后提交在 2026-12-13。
- `zus12873/UniXNU` 的 `main` 为 `dff276535db3ac394f628cec58a718cd46c20ac2`（旧于当前官方 main），`huanmeng/main` 仍为 `77b6ba9...`。
- `zus12873/UniXNU-sheng` 默认 `main` 为 `bc05635a483d69a6c51cafd44723372b66c941f3`（2026-11-16），`huanmeng/main` 为 `25d8b33...`（2026-12-09）。该仓的最新活动在分支而非 default main：`feat/sheng-standby-psci-ifpc-gpu-tuning` 头为 `48e6ba416af2d021382d8c204934b820061244f1`（2026-12-14 14:35:15 +0800），是 UniXNU-sheng PR #183 的源分支；含 11 个相对 main 的新提交，并横跨 52 个文件。
- `zus12873/UniXNU-sheng` 其他分支：`feat/sheng-battery-smart-chg-bypass` `f724636`（12-07）、`feat/macos-native-multitouch-trackpad` `1f57fda`（12-07）、`feat/wifi-awdl-perf` `b25f6fa`（12-07）；`fix/macos-ci-mps-default`、`feat/enable-jobs`、`fix/watchdog-policy-harness`、`fix/macos-cover-lid-touch` 都在 11-16 或更早。最新分支对应的官方 PR #183 尚未合入。
- 三个官方/社区 `main` 与 [2026-12-14 基线](#2026-12-14-基线未完成逐文件审计) 相同；这两天所称的更新是它们在 12-12/12-13 已合入或提交的内容，工作区源码尚未包含这些提交。

### 12-12 至 12-14 的实际更新

| 来源 | 变更 | 判断 |
|---|---|---|
| UniXNU PR #366，`46e7331` | macOS 27.3 内核：去除 DEVELOPMENT/UBSan 调试开销、>8 GiB 空闲 compressor 限额调整、locationd os_state 死锁修复；6 个文件 | 本地已有 locationd 补丁和 idle-compressor 补丁，但未找到 `macos-perf-strip-dev-overhead.patch`；B：需做小范围移植并验证 |
| UniXNU PR #355，`c78a0a3` | 预链接 AppleTopCaseDriverV2，支持内置多点触控 trackpad；3 个文件 | 本地 profile 已包含 AppleTopCaseDriverV2；D：本地已有同类实现，需做内容级差异确认 |
| UniXNU PR #352，`f6f0a68` | wallpaper-first / lightweight-first 有序会话恢复服务；7 个文件、约 4,163 行新增 | 本地已有 `scripts/session-restorer/sheng-session-restorer.m` 与 NGPUADD2 集成，名称和结构不同；D：按需对照，禁止重复移植 |
| UniXNU-sheng PR #178，`639d6a0` | macOS awdl0/AirDrop、Wi-Fi 日志导出和数据路径优化；21 个文件 | 本地已有 `package/WifiAwdl.cpp`、`WifiAwdlCore.h` 及大量 Wi-Fi/AWDL 提交；D：先做文件级对照，再决定是否吸收后续修正 |
| mi6spro `0647e29` | 16GB+1TB 方案：XNU 48 页补丁、`patch_uefi_16gb.py`、`macos` 分区 rootlayout 补丁、kShimC 引导链；另加 PR #366 perf 与 R12 thermal 说明 | **16GB+1TB 当前主路线（用户指定）**；1 TB 的 512GB `macos` 分区创建脚本不在仓库内，当前设备仍以 971.42GiB `userdata` 为准；thermal 部分不整体覆盖本机实测调优 |

### 尚未合入但需要关注的 PR

- **UniXNU-sheng #183**：`feat/sheng-standby-psci-ifpc-gpu-tuning`，头提交 `48e6ba4...`（2026-12-14）。52 个文件、约 11,431 行新增，覆盖显示 standby、面板偏置冷启动、硬件 VBlank IRQ、PSCI sleep、Wi-Fi ASPM/M3、亮屏省电与 GPU IFPC/LLCC 等。属于 G：方向直接关系续航、温控和休眠，但尚未合入，改动过大，当前只跟踪，不合并。
- **UniXNU #371**：多 `memory` bank 的 ADT handoff，2 个文件，约 159 行测试与生成器改动。与 16 GB 内存分析直接相关，属于 G：可作下一步离线设计参考，尚未合入。
- **UniXNU #372 / #373 / #374**：分别涉及 discover-only workloop 探测、Darwin 26 部分 syscall 语义和 XNU 汇编预处理参数；当前不阻塞 macOS 27.3 的既有路线，暂不纳入本轮候选。
- 2026-12-14 06:38 UTC 的 Actions 运行只显示 `Device documentation` 对 PR #183 分支成功；2026-12-12 的 main 运行也只是文档工作流成功。审阅范围内未见这些新提交对应的内核打包/编译成功证据。PR 或文档 CI 成功不能替代源码差异、构建和真机验证。

### 本地差异基线

- WSL `/root/sheng/UniXNU`（`77b6ba9...`）与官方 `main`（`46e7331...`）已分叉：按提交图，官方独有 71 个提交，本地独有 119 个；本地还带未提交修改。
- WSL `/root/sheng/device-hm`（`25d8b33...`）与官方 `main`（`639d6a0...`）已分叉：官方独有 71 个提交，本地独有 247 个；本地另有 `board.toml`、`BootLog.c`、`BootReset.c` 修改和 6 个未跟踪补丁。
- 本地 `work/mi6spro`（`053ffe1...`）比上游 `main` 少 1 个可快进提交（`0647e29`）。它是参考副本，本轮未更新。
- 上述提交数只说明历史关系，不等同于文件差异。官方提交与本地若干提交可能实现同一功能但 SHA 不同；下一步必须逐个文件对照，禁止把官方 `main` 直接 merge 或 pull 进本地工作区。

### 下一步建议

1. 先保持 P0-07 基线；平板若不再马上做测试，先退出 Fastboot 回 macOS，本轮不写入任何分区。
2. 做 #366 的定向评估，优先检查仅缺失的 `macos-perf-strip-dev-overhead` 补丁及其与本地生成脚本、内核参数和页面表改动的兼容性；只有离线构建与校验通过后才安排上机。
3. 16 GB + 1 TB 以本项目的 UniXNU managed-window/源码链为主，借鉴 mi6spro：保留我们的 `uefi-sheng`（已支持缺失 `ddr_size`），用 48 页 bootstrap、loader/generator 16 GiB 上限和 14 GiB window（floor `0x880000000`）作为下一离线候选；1 TB 借鉴 `macos` 分区/455GiB Data 与 ShengUfs 查找补丁，分区创建另行规划。13 GiB window 已撤回。
4. 对 zus PR #183 分支先做只读文件级审查，标出它与本地 `huanmeng/main` 的交集、可独立拆分的显示/PSCI/电源/Wi-Fi 改动和冲突面；等待合入及真实设备证据后再评估构建。Wi-Fi 本地已有 AWDL 实现，下一步先按文件对照而非重新移植。
5. 每个候选保留独立名称、离线校验和回退方案；本轮未认领任务、未修改核心代码。

## 2026-12-14 基线（未完成逐文件审计）

本文件只记录已核对的公开远端引用，不把远端提交、PR CI 或网页描述当作本机已移植、已构建或已实机验证。此前 `git ls-remote` 只读查询返回：

| 来源 | 当时 `main` HEAD | 已知本地对照 | 状态 |
|---|---|---|---|
| [sheng Actions](https://github.com/UniXNU/UniXNU-sheng/actions) | 与设备仓库对应；按工作流运行及对应 commit 逐项查 | 未有完整运行清单基线 | 待逐项比较 |
| [幻梦设备仓库](https://github.com/UniXNU/UniXNU-sheng) | `639d6a008625ea9c47c5f1f59cc43bbc1641c5fb` | WSL 设备仓库 `25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116` | 有差异，未移植 |
| [群友-不知](https://github.com/meqinxi-hub/mi6spro) | `0647e291fc4c1bc2b7cb28d8d171ec66629d3bbd` | 工作目录副本 `053ffe14944c1c43b02918d6a0d36903e609cde9` | 有差异，未移植 |
| [UniXNU 官方](https://github.com/UniXNU/UniXNU) | `46e733132a52b16fb92f12802cfbe244814e6f2b` | WSL UniXNU `77b6ba9f91412f4956ebbbb089c567cbd88dbff8`（另有历史派生） | 有差异，未移植 |

Actions 页面当时显示设备文档工作流对应 Wi-Fi 性能提交 `639d6a0` 成功，也显示待机、PSCI、电源调校 PR 的文档工作流成功；**文档工作流成功不是内核构建或平板实测结论，PR 也不能自动视为主线已合并。** 本次没有做完整文件级差异审计，不据此改动优先级或宣称修复。

每周由一方登记：查询时间、四来源 HEAD、从上述基线新增的提交及文件、相关 CI 的真实类型与结论、本地 diff、A–G 复用分类、风险和验证计划；另一方读取后只补充核验。只能只读访问公开上游，未经用户授权不得上传本地项目内容。
