# WorkBuddy 上游排查任务

目标：根据上游项目代码，为当前平板 macOS 的问题找出可执行修复或明确的大小/边界；不要直接刷机，不要改根/Data/分区。结果交给用户/DSH 执行。

必读：

- `docs/CURRENT_ISSUES_20261216.md`
- `docs/PR183_HANDOFF.md`
- `docs/TASKS.md`
- `work/P1/1tb/PROGRESS.md`

## 当前最高优先级：Safari 页面导致 WindowServer/CoreAnimation 递归卡死

已知现象：在 P1 fastmenu macOS 上打开 `xfltd.org`，整机卡死；采样到 WindowServer 91.3% CPU，堆栈反复在 `CA::OGL::render_layers` ↔ `CA::OGL::ImagingNode::render` ↔ `CA::OGL::LayerNode::apply`；终止 Safari 后 WindowServer 0.7%。当前没有 kernel panic，GPU 设备/`NativeAdrenoMetal` 存在。

请上游只读检索：

- https://github.com/UniXNU/UniXNU-sheng
- https://github.com/UniXNU/UniXNU
- https://github.com/zus12873/UniXNU-sheng
- https://github.com/UniXNU/UniXNU-sheng/pull/183
- https://github.com/meqinxi-hub/mi6spro
- PR #183 的 `feat/sheng-standby-psci-ifpc-gpu-tuning`、`feat/wifi-awdl-perf` 和相关 GPU/display/WindowServer 改动。

关键词：`CA::OGL::render_layers`、`CompositorMetal`、`WindowServer`、`CoreAnimation`、`Safari`、`WebKit`、`ca-triple-buffer`、`fb-half`、`fb-gpu`、`dpu-scanout`、`vsync`、`gpu-dcvs`、`gpu-metal`、`gpu-ifpc`、`gpu-llcc`、`metal2vulkan`、`dirty region`、`layer`。

需要回答：

1. 这是 Apple 私有 SkyLight/QuartzCore 递归 bug，还是 UniXNU 的 GPU/display/compositor 参数/驱动路径能改变它？
2. 若能修，给出具体上游 commit、文件、行号、适用分支、最小补丁和 boot args。
3. 若不能在系统侧修，给出页面/浏览器层规避方式（如 Safari 设置、关闭哪些功能、禁用恢复标签、替代浏览器）和验证方法。
4. 用本机实时采样验证：打开普通页面 vs 目标页面的 WindowServer CPU/栈差异；但不要在设备已卡死时继续重复打开。

## 第二优先级：PR #183 全量合并与 hybrid 启动失败

- 当前 hybrid 不是全量 PR；P1 core/companion API 不一致，导致 `sheng_fairplay_diag_text` 9 参 vs 4 参、`armcpu_sleep_register_deep` 等缺失。
- 找出 PR #183 稳定构建需要的 `UniXNU` core、ArmCpu、GopFramebuffer、Ath12kWifi、ShengUfs 等版本。
- 产出「PR 全量代码 + P1 14G/16GB/455G/旧 root」的最小合并方案；保留 `gpu-bundle-system=0`。
- 另需定位 hybrid 循环停在 UniXNU 菜单的原因，避免继续盲刷。

## 建议输出格式

每项问题一节：

- 上游仓库、commit/PR、文件/行
- 现象与证据
- 根因假设
- 最小修改/参数
- 预期效果/风险
- 回退
- 需要 DSH 执行的命令（只写命令，不直接执行）

所有工作保持只读；不得触碰设备的 `boot_a`、`vendor_boot_a`、root、Data、Android userdata。
