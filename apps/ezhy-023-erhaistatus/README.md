# EZHY-023 r2 — ErhaiStatus 设备适配（小米 Pad 6S Pro 12.4 / sheng）

## 项目来源与署名 / Credits

本目录是 **EzhyCc 的第三方应用侧适配**，基于 **yzddmr6 及贡献者** 的 **ErhaiStatus v1.2.0** 制作，不是 ErhaiStatus 原作者或 UniXNU 官方发布的版本，也不代表上游作者对本适配的认可或背书。

- **应用基座（上游项目）**：[ErhaiStatus](https://github.com/yzddmr6/ErhaiStatus)，作者 **yzddmr6 及贡献者**，版本 **v1.2.0**，基线 commit `ca105278565a7bbdecfa836737e0003fbe9a3614`。
- **版权与许可证**：`Copyright (c) 2026 yzddmr6 and contributors`，**BSD-2-Clause-Patent**。上游许可证全文见本目录 [LICENSE](LICENSE)，r2 的修改与分发保留该许可证、版权声明和署名。
- **设备平台背景**：[UniXNU](https://github.com/UniXNU) / [UniXNU-sheng](https://github.com/UniXNU/UniXNU-sheng) 项目；本适配面向在小米 Pad 6S Pro 12.4（`sheng`）上运行的 UniXNU macOS。真机验证平台版本为 v1.0.2.5。本目录不包含平台内核、镜像或刷机包。
- **r2 适配维护**：EzhyCc；实现、构建与验收由 DSH 执行。本适配只修改 ErhaiStatus 应用及隔离 profile，不改 DTB、设备树、内核、启动镜像或分区。

## 文件

- `erhaistatus-input.canonical.diff`：EZHY-022 的规范基线补丁（`ca105278` 之后、EZHY-023 之前的 `Profile.m` / `SystemMetrics.m` 适配，3,108 B，SHA-256 `cfe757b3c4344713656e220f02736653b40cf494f6abfca5e19585a4b120349b`）。
- `ErhaiStatus-v1.2.0-ezhy023-r2.patch`：r2 累积补丁（38,740 B，SHA-256 `4d2b57ee1fb86657206e2de8d374339bb825bc66853bcededd79d26c77c763bb`），包含前代电源/温度修复和本次 r2 修改；在 `ca105278` 上先应用 `erhaistatus-input.canonical.diff`，再应用本补丁。
- `profile.json5`：规范设备 profile（230 B，SHA-256 `6f1a4b3ddfc91f553701bb2c7331bb0a270542e6c671a722dc29c5beb46e7de3`），内容为设备名 `Xiaomi Pad 6S Pro 12.4`、iPad 横屏图标、Adreno 740 和 `kern.unixnu_diag` CPU/GPU 温度源；不写死平台版本，不含自动更新配置。
- `LICENSE`：上游 ErhaiStatus 的 BSD-2-Clause-Patent 许可证原文。
- `SHA256SUMS.txt`：本目录公开文本文件的 SHA-256 清单。

## 源码复现

```sh
git clone https://github.com/yzddmr6/ErhaiStatus.git ErhaiStatus
cd ErhaiStatus
git checkout ca105278565a7bbdecfa836737e0003fbe9a3614
git apply --check ../erhaistatus-input.canonical.diff
git apply ../erhaistatus-input.canonical.diff
git apply --check ../ErhaiStatus-v1.2.0-ezhy023-r2.patch
git apply ../ErhaiStatus-v1.2.0-ezhy023-r2.patch
git diff --check
```

应用成功后，`ErhaiStatus` 源码树即对应 r2。按上游说明使用 macOS SDK、Clang、ld64、`rcodesign` 和上游 `build.py` 构建；本次构建设置 `ARCHS=arm64` 与 `ERHAI_OFFLINE_BUILD=1`，使用 ad-hoc 签名。验证环境为 macOS 27.3 arm64、Apple clang 21.0.0、CommandLineTools SDK 和 Python 3.12.10。

## r2 修改摘要

- `device.name` 可选覆盖显示名；空值、纯空格或非字符串回退到原 `product-name` / `hw.model` / Mac 名称。设备名来自 profile，不把 Xiaomi 名称硬编码到通用指标逻辑。
- 动态平台版本：仅在无法使用 `platform.directory` 或已有平台版本时，读取已启动内核的 `kern.boot_payload_memory` 中 GpuAddon 实际加载字节数，再核对落盘标记文件 SHA-256 与内嵌版本。v1.0.2.5 使用 `ezhy-update.py`（`c2c03a80…`）；v1.0.2.6 为预登记候选（`EZHYUpdates.app/Contents/Info.plist`，`2f8961e7…`）。不满足三重指纹或版本无效时隐藏胶囊，不显示猜测值。
- `ErhaiVersionLabel` 保证单个 `v` 前缀；`readVersion:` 兼容 `v1.0.2.5`/`1.0.2.5` 与 `commit=`，拒绝 `unknown`、空值、`0.0.0`、`vv…` 等异常值。
- 顶栏布局优先保留标题、版本胶囊和更多按钮，空间不足时截断标题；隐藏胶囊时不留空白。
- 离线构建在 Info.plist 写入 `ErhaiStatusOfflineBuild=true`；应用更新与平台更新控制器均不创建，版本胶囊仅展示，关于窗口提示离线定制构建。分享 profile 不配置 `platform.github` 或 `platform.upgrade`。
- 保留 `ShengBattery` 回退、`kern.unixnu_diag` 的 `[thermal]` CPU/GPU 温度解析、Adreno 740、`ipad.landscape`、内置 profile、外置 profile 优先和旧 profile 兼容。

## 验证状态与边界

- 已在 macOS 27.3（`26C5035r`）、sheng 平台 v1.0.2.5 上完成独立构建、测试与隔离安装；`TESTS_EXIT=0`、`BUILD_EXIT=0`、`CODESIGN_VERIFY_EXIT=0`，应用内置渲染快照显示设备名 `Xiaomi Pad 6S Pro 12.4`、版本胶囊 `v1.0.2.5`、电源与 CPU/GPU 温度读数正常。
- 状态为 **DEVICE_TEST**（未标 DONE/VERIFIED）：实体屏幕菜单栏与关于窗口仍待用户目视确认；长期稳定性、休眠唤醒、重启后行为、签名放行等未验证。版本识别是已知发布镜像指纹表，后续新镜像需要更新指纹表或由平台提供正式版本文件。
- 公开目录只包含补丁、profile、许可证与文档；不包含编译后的 App、截图、原始设备日志、SSH 地址、镜像、密钥或设备专属数据。

## 上游链接

- ErhaiStatus（应用原作者 yzddmr6 及贡献者）：<https://github.com/yzddmr6/ErhaiStatus>
- UniXNU-sheng（设备平台）：<https://github.com/UniXNU/UniXNU-sheng>
