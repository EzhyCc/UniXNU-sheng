# 历史失败方案与复现条件

## 2026-12-14：`gpu-bundle-system=1` 导致 WindowServer 无 Metal 设备

- 问题描述：macOS 27.3 镜像启用 `gpu-bundle-system=1` 后，WindowServer 找不到可用的 Metal/GPU bundle，界面无法正常保留。
- 记录者/来源：Codex 与群友反馈；DSH 核对 PR #183 源分支和官方/本地 BootWatchdogPolicy 差异。DSH 本轮未在本机复现该故障。
- 使用的代码版本：PR #183 源分支 `feat/sheng-standby-psci-ifpc-gpu-tuning` `48e6ba4`；该参数也存在于其官方 main 基线。
- 关键位置：`package/BootWatchdogPolicy.c` 的内置 macOS 启动参数中的 `gpu-bundle-system=1`。
- 失败现象：上游记录为 WindowServer 等待 Metal 设备超时并在 `WSSystemCanCompositeWithMetal` 中止；群友报告为 `/Library/GPUBundles` 被覆盖为空目录 `/private/var/ngpu/no-bundles`，`Metal.framework` 找不到 `NativeAdrenoMetal.bundle`。
- 当前结论：该开关保持关闭。以 `huanmeng/main` 的 `BootWatchdogPolicy.c` 为基线，移除 `gpu-bundle-system=1`，保留/恢复完整 `vmm-hide` 与 `ReportMemoryException` 禁用项；本地已知的 `platform-sleep=1`、`gop-timed-present=1` 等参数继续保留。
- 重新尝试条件：只有 IOGPU 的 trusted-bundle 路径检查完成修复并有新的实机证据时才评估；任何重试都要独立命名、记录启动参数，并验证 WindowServer/NativeAdrenoMetal 正常。不得在未验证情况下恢复该参数。
