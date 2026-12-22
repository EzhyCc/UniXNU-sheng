# EZHY-011 DSH 独立候选：关闭固件内 Image Verification

## 背景

Codex 的最新实机证据（2026-12-22 08:05）：从中文卡片菜单选择 HyperOS 后 `LoadImage` 返回 `Access Denied (0xF)`，屏幕记录 `SB1 SM0 DB3041 A0`。固件构建命令带 `-D ENABLE_SECUREBOOT=1`，因此 `SecurityStubDxe` 链接了 `DxeImageVerificationLib`；原厂 Android 内核 PE 无嵌入签名，`LoadImage` 在进入 `StartImage` 前即被拒绝。

## 本候选的改动

- 继承 `cards`（run.IBT0dx）的菜单与 DTB 修复，再叠加 `diagnose.py`、`abl.py`、`auth.py` 的现有诊断/ABL-DTB 修复。
- 构建固件时仅通过 `UNIXNU_FIRMWARE_DEFINES=ENABLE_SECUREBOOT=0` 覆盖板级编译开关；不修改 `board.toml` 或系统源码，不刷写设备。
- 关闭该开关后 `DxeImageVerificationLib` 不再编进固件，`LoadImage` 不再执行镜像签名校验；macOS 路径与 Android 路径的加载逻辑不变。
- 保留 Auth 诊断输出，若仍返回 0xF，屏幕会显示新的 SB/SM/DB/A 状态行，便于定位。

## 运行

在 Windows 侧执行：`wsl.exe -u root -e unshare -m bash "/mnt/c/SGL/快速访问/Documents/ChatGPT/小米pad 6s pro刷macOS/work/P1/ezhy-011/dsh-nosb/build.sh"`。脚本检测到与 PID 1 共用挂载命名空间时会拒绝运行，避免 overlay 绑定泄漏到全局。

产物：`ezhy-011-8315fb25311d-offline.img`（92,246,016 B，SHA256 `8315fb25311d4a04340e58392274bef839f5ef6dc40607602aea3969435a3198`），`SILICIUM_UEFI.fd`（3,145,728 B，SHA256 `5d6708724ea90d2ecf1bde1de57dc31d44ec2ebaaea476598ecd177045eb3003`）、`firmware.log`、`menu.patch`。

离线核验结果（2026-12-22 08:16 +08）：构建命令含 `-D ENABLE_SECUREBOOT=0`；SecurityStubDxe 的 map 中 `DxeImageVerification` 引用为 0，构建输出中没有该库；`pack.py` 对修复后镜像做 gzip/ramdisk/FAT 回读，菜单与 Android 内核逐字节一致（内核 SHA256 `f5acfde209dbc87f86ed5f0ecff1dc52d3b51638cc30932fd5cab38e7f71afee`）。第一次尝试缺少 `unshare -m` 造成 overlay 绑定残留在 WSL 全局命名空间，已 unmount 并恢复原始 `/root/sheng/ezhy-010` 视图；`build.sh` 现含私有命名空间自检。

## 验证边界

- 仅离线：构建退出码、编译命令中的开关值、FD 生成、FAT 回读、菜单/内核逐字节校验由 `pack.py` 完成。
- 尚未在平板临时启动；未刷写。需用户当轮明确授权后才可 `fastboot boot` 本产物。
- 若关闭固件内生校验后仍 0xF，则问题不在 DxeImageVerificationLib 的签名路径，下一步应检查 `CoreLoadImageCommon` 的其他 Access Denied 分支。
