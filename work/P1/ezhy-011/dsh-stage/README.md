# EZHY-011 DSH 卡片状态行阶段诊断

## 背景

`dsh-trace`（`e36556d7…`）临时启动后，设备回到已刷写的 kShimC 外层菜单，没有取得阶段画面。该版本的阶段标记走 `gST->ConOut->OutputString`；本轮改成复用已验证的卡片渲染器，以免触碰 ConOut 路径。

## 改动

- 继承 `cards`（`run.IBT0dx/upper`）并叠加 `diagnose.py`、`abl.py`、`auth.py`；构建开关仍为 `UNIXNU_FIRMWARE_DEFINES=ENABLE_SECUREBOOT=0`。
- `Menu.c`：保存已成功绘制的 `Ui/Config/Selected`；导出 `UniXNUCardBootStage()`，传入 `Ms=-98` 时把状态行改为 `BOOT: <阶段>`，其余倒计时/错误/暂停逻辑不变。
- `Boot.c`：仅对 `android` 条目，在每个阶段赋值后调用 `UniXNUCardBootStage(EzhyStage)`，并在 `LoadImage` 成功后显示 `LoadImage OK`、在 `StartImage` 返回后显示 `StartImage returned`。
- 阶段顺序：`ABL DTB` → `ABL initrd` → `Range` → `LoadFile2` → `Path` → `LoadImage` → `LoadImage OK` → `StartImage`（→ `StartImage returned`）。
- 不改 macOS 路径，不改 `board.toml`，不刷写。

## 产物

- `ezhy-011-4d9067ba74c4-offline.img`，92,246,016 B，SHA256 `4d9067ba74c4e6482526c0afe517e3a37e6ebfd27a807b04a4853c8924038dcf`
- `SILICIUM_UEFI.fd`，SHA256 `05aec60b7780b55d3267be5281c5bdbb4b6375cfcbf440977356685fe7ba7233`
- 离线核验：`UniXNU.efi` 392,704 B，含 `LoadImage OK` 与 `StartImage returned` 字符串；`SecurityStubDxe.map` 无 `DxeImageVerification`；`FVMAIN 99%Full` 4096000 总 / 4094808 用 / 1192 空闲；`pack.py` FAT 回读通过；Android 内核 SHA256 `f5acfde2…` 未变。

## 使用

设备进入 Fastboot 并获当轮授权后执行：

```powershell
fastboot -s d48878fe boot "C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\ezhy-011\dsh-stage\ezhy-011-4d9067ba74c4-offline.img"
```

选择或等待默认 HyperOS 启动，记录卡片状态行最后停留的 `BOOT:` 阶段。未在本候选上实机验证。

## 复现

```powershell
wsl.exe -u root -e unshare -m bash "/mnt/c/SGL/快速访问/Documents/ChatGPT/小米pad 6s pro刷macOS/work/P1/ezhy-011/dsh-stage/build.sh"
```
