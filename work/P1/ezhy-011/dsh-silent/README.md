# EZHY-011 DSH 静音 ConOut 候选

## 依据

`dsh-stage` 实机照片确认状态行为 `BOOT: StartImage`：`LoadImage` 已通过，但 `StartImage` 未返回。内核内嵌配置（从 `IKCFG_ST` 解出）：`CONFIG_EFI_STUB=y`、`CONFIG_EFI=y`、`CONFIG_CONSOLE_LOGLEVEL_DEFAULT=7`、`CONFIG_EFI_GENERIC_STUB=y`、`CONFIG_EFI_PARAMS_FROM_FDT=y`、`CONFIG_EFI_EARLYCON=y`、`CONFIG_CMDLINE_EXTEND=y`。

Linux 5.15 arm64 EFI stub 在 `efi_pe_entry()` 的最早可见输出是 `efi_info("Booting Linux Kernel...\n")`，其 `efi_puts()` 直接调用 `efi_system_table->con_out->output_string()`。实机 `BOOT: StartImage` 画面没有任何 `EFI stub:` 文本；此前 `dsh-trace` 在 BootEntry 调用 ConOut 也导致回退 kShimC。当前把「卡片 UI 生命周期内使用 `gST->ConOut`」列为首要嫌疑。

## 改动

- 在 `dsh-stage` 基础上，于 Android 条目调用 `StartImage` 前：
  - 复制 `gST->ConOut`/`gST->StdErr` 协议对象到静态副本；
  - 将副本的 `OutputString` 换成只返回 `EFI_SUCCESS` 的 `SilentOutputString`；
  - 把 `gST->ConOut`/`gST->StdErr` 指向静音副本。
- `StartImage` 返回后恢复原协议指针。
- 只影响 Android 路径；卡片阶段显示仍保留；macOS 路径不变。
- 构建仍为 `UNIXNU_FIRMWARE_DEFINES=ENABLE_SECUREBOOT=0`。

`SilentOutputString` 仅替换 `OutputString`；`Mode` 等指针沿用原协议对象，供内核 EFI stub 可能读取字段。不修改真实控制台/串口硬件。

## 产物

- `ezhy-011-fa6a8c2b407b-offline.img`，92,246,016 B，SHA256 `fa6a8c2b407b207d8303d16faa9e8e8a02d7f92585afd22d7d7d01bdb31b4f88`
- `SILICIUM_UEFI.fd`，SHA256 `8ca5f7de00b8cf0b1231f1ad08c4dd635c153731d32baf40fe87cb8af0a9dd91`
- `pack.py` 回读 FAT 通过；Android 内核 SHA256 仍为 `f5acfde2…`。

## 验证边界

当前离线校验已完成；未在平板启动本候选。若该候选能越过 `StartImage` 并进入 HyperOS，则确认 EFI stub 的 ConOut 输出路径是阻断点。若仍停在 `StartImage` 且无返回，则需要转而验证 EFI stub 在 `setup_graphics`/`allocate_new_fdt_and_exit_boot` 的停点（需另加更早的内核侧/固件侧证据）。

## 使用

设备进入 Fastboot 并获当轮授权后：

```powershell
fastboot -s d48878fe boot "C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\ezhy-011\dsh-silent\ezhy-011-fa6a8c2b407b-offline.img"
```
