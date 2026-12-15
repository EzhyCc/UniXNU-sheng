# 平板当前问题清单（2026-12-16）

## 0. 当前现场

- 设备：Xiaomi Pad 6S Pro `sheng`，SM8550，16 GB RAM，1 TB UFS，serial `d48878fe`。
- 当前 boot：`boot_a-kShimC-android-macos-fastmenu.img`（SHA256 `7e68cac62f4488e0b5a7f7dcaec7360d0f16579af4b403bbf4b6181d3cb80a59`），P1 可启动镜像。
- 当前 macOS：27.3 Beta（26C5035r），Data 总容量 488.55 GB（455 GiB），内存约 14.96 GB。
- 当前状态：Safari 已被终止，WindowServer CPU 已从 91.3% 降到 0.7%；系统仍可运行。SSH 可用（凭据由用户本地提供，不写入仓库）。
- PR #183 hybrid **不是当前 boot**：曾刷入并在 UniXNU 菜单循环，已回退到上面的 fastmenu 镜像。旧 root、Android `userdata`、`vendor_boot_a` 未改。
- GPU 设备存在：`AGXAccelerator`、`MetalPluginName=NativeAdrenoMetal`，WindowServer 有 `AGXDeviceUserClient`；`gpu-bundle-system=0`。

## 1. P0：Safari 打开网页触发 WindowServer/CoreAnimation 递归渲染、整机卡死

### 复现/用户观察

- 用户在平板 Safari 打开 `xfltd.org` 网页后，系统卡死。
- 强制断电重启后，2026-12-15 08:18 PST 启动到当前 P1 macOS；随后 Safari 和 WebContent 仍处于运行状态。
- 当前通过 SSH 采样：WindowServer 91.3% CPU，Safari 13.7%，`com.apple.WebKit.WebContent` 22.3%，`com.apple.WebKit.GPU` 2.1%。
- 执行 `pkill -x Safari` 后，WindowServer 降到 0.7%，系统恢复。因此触发者是 Safari/当前页面，而不是内核或磁盘。

### 证据

- 前一轮 boot（2026-12-15 08:03–08:18 PST）中存在：
  - `/Library/Logs/DiagnosticReports/spindump-2026-12-15-080914.ips`
  - `/Library/Logs/DiagnosticReports/shutdown_stall_2026-12-15-075312_MacBook-Pro.shutdownStall`
- 没有发现 kernel panic 文件，也没有 Safari 或 WindowServer 的独立崩溃 `.ips`；表现为系统级挂起/非常高的 WindowServer CPU。
- 当前 `sample WindowServer` 堆栈反复出现（不是单次正常渲染）：
  - `WS::Displays::SLCADisplay::render_update`
  - `CompositorMetal::CompositeLayersToDestination`
  - `CompositorMetal::composite`
  - `CARenderOGLRenderDisplayWithOptions`
  - `CA::OGL::render`
  - `CA::OGL::render_layers`
  - `CA::OGL::ImagingNode::render`
  - `CA::OGL::LayerNode::apply`
  - 随后再次进入 `CA::OGL::render_layers`，形成极深层/近似无限递归。
- 在 08:08 的 Safari 日志中还能看到 Safari.SearchHelper 的 TLS/QUIC 连接失败（`Connection reset by peer`、`errSSL`）；这属于同时存在的网络错误，尚未证明是系统卡死主因。

### 初步判断

- 直接原因位于 **WindowServer/QuartzCore/SkyLight 的 CoreAnimation 层树渲染**：页面产生/激活了极深层 layer 树，CA::OGL 递归消耗 CPU，WindowServer 被拖死。
- 目前没有证据证明是 `AGXAccelerator`/`NativeAdrenoMetal` 驱动返回 GPU timeout，也没有 kernel panic；但 GPU 合成路径可能参与，需要上游代码核查。
- 暂不把 `xfltd.org` 当成恶意页面定论；以“复杂/深层 Safari 页面触发 CA 渲染递归”记录。

### 临时规避

- 不重新打开 `xfltd.org`，关闭 Safari 的恢复标签/该页面。
- 如再次出现高 CPU/卡顿，先终止 Safari（SSH 可用时 `pkill -x Safari`），不要立即断电。
- 若 SSH 也不通，再按电源键强制重启。

### 需要 WorkBuddy 根据上游代码找的方案

搜索并对照：

- `UniXNU/UniXNU-sheng`、`UniXNU/UniXNU`、`zus12873/UniXNU-sheng`、`mi6spro` 及 PR #183 的 GPU/显示/合成相关提交。
- 关键搜索词：`CA::OGL::render_layers`、`CompositorMetal`、`WindowServer`、`CoreAnimation`、`Safari`、`WebKit`、`ca-triple-buffer`、`fb-half`、`fb-gpu`、`dpu-scanout`、`vsync`、`gpu-dcvs`、`gpu-metal`、`gpu-ifpc`、`gpu-llcc`、`metal2vulkan`、`dirty region`、`layer`。
- 重点确认：是否存在上游 compositor/GPU/display 路径补丁、参数或 workaround 能避免这种 CA 递归/极端 CPU；如果是 Apple 私有 SkyLight/QuartzCore bug，请明确给出“无法在 UniXNU 侧修复”的证据，并提出浏览器/页面级规避方案。
- 交付：上游 commit/文件/行号、最小测试步骤、预期效果、风险与回退；不要直接改设备。

### EZHY-006 执行结果（2026-12-16 00:50 +08:00）

- B0 已读：当前 bootargs 有 `ca-triple-buffer=1`，没有 `vsync-fixed=1`。
- A1 已做并保留：Safari 会话恢复关闭、`OpenWindows` 删除、`NewWindowBehavior=0`、Develop 菜单开启。
- A2/A3 已测试后回滚：通过 defaults 关闭 WebGL、GPU Process DOM/Canvas；xfltd 页面仍使 WindowServer 持续 65–85%，普通 apple.com 正常。
- A4：测试期间 watchdog 在线，未再次发生长时间完全卡死；但页面问题未消除，只是 35 秒后手动终止 Safari。
- 结论：A 方案暂未形成可宣布的规避；B2（`ca-triple-buffer=0`）尚待用户授权与 Fastboot，B3 当前无变量。
- 详细记录：`work/P1/safari-hang/EXECUTION_20261216.md`；上游方案：`work/P1/safari-hang/SOLUTION.md`。

## 2. P1：PR #183 hybrid 首次启动失败，且不是全量 PR

- 已刷入并尝试启动的 hybrid：
  - `boot_a-kShimC-android-macos-pr183-hybrid.img`
  - SHA256 `ff929286a0f41f7ad276c62c73598620c8d968e123c3b437df1b9af41ea6b3c0`
  - 结果：反复停在 UniXNU 菜单，没有进入 macOS；已回退到 fastmenu。
- 该内核的原始/封印 SHA 和构建命令见 `docs/PR183_HANDOFF.md`。
- 当前 hybrid 是在 P1 core 基座上合并 PR #183 的 GPU/显示代码，部分文件保留 P1、部分 hook 用 stub；**不是全量稳定 PR**。
- 已知全量阻塞：PR 与 P1 core/companion API 不一致，如 `sheng_fairplay_diag_text` 9 参 vs 4 参、`armcpu_sleep_register_deep` 缺失、P1-only package/submodule 版本差异。
- 下一步需要录到选 Boot 后回到菜单前的屏幕/panic，或从内核串口/日志定位；不要重复盲刷。

## 3. P1：总体 GPU/UI 性能和“系统设置卡顿”尚未量化

- 用户反馈系统设置页面都会卡。
- 已确认 GPU 栈加载、WindowServer 有 AGX 客户端；但当前采样显示 WindowServer 会进入高 CPU 的 CA 递归路径。
- 需要区分：页面级 CA 递归、WindowServer 常规合成、CPU 调度、Metal/NativeAdrenoMetal 前端、LLCC/IFPC 参数。
- PR #183 的 GPU IFPC/LLCC/DCVS 代码是否真正生效、默认值是什么，仍待上游核对和 A/B。

## 4. P2：kShimC 外层菜单启动耗时

- 用户反馈外层菜单启动超过 20 秒；已登记 `docs/TASKS.md`，后续优化，不影响当前启动。

## 5. P2：尚待回归

- 正常重启是否稳定回 kShimC 菜单（bootreset patch 已在当前内核源内）。
- Android 外层菜单入口是否可启动，且不触碰 userdata。
- 1 秒内层菜单默认 Boot 的长期稳定性。
- 长期触控/声音/散热/充电验证。
