# EZHY-011 DSH 阶段标记诊断候选

## 目的

`dsh-nosb` 候选启动后，用户照片显示状态行 `HyperOS / Boot...`，未见 `0xF`，说明 `LoadImage` 已通过。为确认后续停在 `LoadImage` 之后哪一步（DTB/initrd 安装、`StartImage` 或内核早期），在 `Boot.c` 的 Android 路径增加屏幕级阶段标记。

## 改动

- 叠加 `cards` 的 `diagnose.py`、`abl.py`、`auth.py` 与构建开关 `UNIXNU_FIRMWARE_DEFINES=ENABLE_SECUREBOOT=0`。
- `trace.py` 在 `UniXNUBootEntry` 内新增 `TraceStage`：通过 `gST->ConOut->OutputString` 在同一行刷新 `[EZHY] <阶段>`，每次停 100 ms；仅对 `android` 条目启用。
- 阶段顺序：`Entry` → `ABL DTB` → `ABL initrd` → `Range` → `LoadFile2` → `Path` → `LoadImage` → `LoadImage OK` → `StartImage`；若 `StartImage` 返回再打印 `StartImage returned`。
- 不改 macOS 路径，不改 `board.toml`，不刷写设备。

## 产物

- `ezhy-011-e36556d74aba-offline.img`，92,246,016 B，SHA256 `e36556d74aba702fab764bcb7ea6e7ba3c3c981c63825f78f8aff30d0ce51bb8`
- `SILICIUM_UEFI.fd`，SHA256 `f2a173b45294af81cde649d936064c66b1bbdd4d1b78fa67ae1a51fc2617294d`
- 离线核验：`LoadImage OK`、`StartImage returned` 字符串已链接进 `UniXNU.efi`；`SecurityStubDxe.map` 中 `DxeImageVerification` 引用为 0；`pack.py` FAT 回读通过，Android 内核 SHA256 保持 `f5acfde2…`。

## 使用

设备进入 Fastboot 并获当轮授权后执行：

```powershell
fastboot -s d48878fe boot "C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\ezhy-011\dsh-trace\ezhy-011-e36556d74aba-offline.img"
```

选择 HyperOS 后记录最后停留的 `[EZHY]` 阶段并反馈。未在平板启动本候选。

## 复现

```powershell
wsl.exe -u root -e unshare -m bash "/mnt/c/SGL/快速访问/Documents/ChatGPT/小米pad 6s pro刷macOS/work/P1/ezhy-011/dsh-trace/build.sh"
```

脚本要求与 PID 1 不同的挂载命名空间；缺少 `unshare -m` 会拒绝执行，避免 overlay 绑定残留。
