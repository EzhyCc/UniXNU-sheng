# EZHY-011 上游先例检索（2026-12-22）

## 结论

- 同一设备（sheng / SM8550）的上游 `SharkyWoA/UEFI-sheng` **不是用 EFI stub 引导 HyperOS**。它的 UEFI 菜单选中 HyperOS 后写 PMK8550 SDAM2 的一次性 magic，然后冷复位；boot 分区头的 `BootShim.Dualboot.S` 在下次启动读取 magic，清除后直接跳同槽 stock HyperOS 内核。UEFI FD 只是同一镜像里的另一条分支。
- `UniXNU-zizhan` 的 2026-11-17 调研文档独立得出同样判断：UEFI 里新增 `type = "linux"` 条目并走 `LoadImage → StartImage` 的安卓启动路径**尚未验证**，FDT/cmdline/initrd 等价性有多个未知；该文档把“裸机 bootmgr/ABL 原样交接”列为保真回退。
- 因此我们当前尝试的 EFI stub + ABL FDT/initrd 路径属于上游未解决的探索路线；`dsh-silent` 的 ConOut 静音测试只用于排除当前最可疑点。若仍停在 StartImage，下一步应采用 Sharky 的 **SDAM2 magic + BootShim.Dualboot** 方案，而不是继续堆 EFI stub 诊断。

## 上游实现细节

### SharkyWoA/UEFI-sheng

- 仓库：<https://github.com/SharkyWoA/UEFI-sheng>
- 菜单启动代码：<https://raw.githubusercontent.com/SharkyWoA/UEFI-sheng/main/Include/ShengAutoBoot.c>
- BootShim：<https://raw.githubusercontent.com/SharkyWoA/UEFI-sheng/main/BootShim/BootShim.Dualboot.S>
- 关联主项目：<https://github.com/SharkyWoA/SharkyWoA-sheng>

关键调用链：

1. `ShengBootHyperOs()` 读取 boot_a/boot_b 与镜像类型；单槽 Dualboot 时走 `ShengWarmRebootToHyperOs()`，传统双槽才切 GPT/UFS。
2. `ShengWarmRebootToHyperOs()`：
   - 用 SPMI Arbiter v7 写 PMK8550 **SDAM2**（PPID=0x085，字节 0x70..0x73）一次性 magic `SHKY`（0x594B4853）并回读；
   - 清 SDAM0 的 reboot reason 与 misc BCB；
   - 调用 `ShengClearDloadAndSdi()` 清 SDI / TCSR_BOOT_MISC_DETECT，避免 HyperOS 3 的 reset 陷阱；
   - 冷 PSCI reset。
3. `BootShim.Dualboot.S` 位于 stock HyperOS 内核头部：
   - 启动时读同一 SDAM2 magic；
   - 匹配则清 magic，跳到 `_KernelStart`（同槽 stock HyperOS 内核），并保持 ABL 的 x0..x3 不变；
   - 不匹配则把 `SILICIUM_UEFI.fd` 复制到 `FD_BASE=0xA7100000`、清/失效 cache，跳到 UEFI。
4. 其 BootShim 头兼容 ARM64 Image 字段：`text_offset`/`res2` 存 FD_BASE，`image_size`/`res3` 存 FD_SIZE，偏移 0x38 为 `ARM\x64`，0x40 为 `EDK2-MSM`，0x60 为 `SHKYDB01`，并保存原厂 image 信息供反安装。

### UniXNU-zizhan

- 文档：<https://github.com/qiumochen/UniXNU-zizhan/blob/main/docs/research/2026-11-17-m3-bootmenu-port.md>
- §9：现有 UniXNU `Boot.c` 对 `efi/linux` 条目已实现 `LoadImage → LoadOptions → StartImage`，但 zizhan 配置没有菜单条目。
- §10：A 方案（EFI stub 启安卓）必须解决 live FDT、cmdline、vendor_ramdisk + boot_ramdisk + bootconfig、`kaslr-seed`、旧 `/chosen` 清理等；文档明确写“EFI stub 能否启动 Android 且 FDT/bootconfig 等价（未验证）”。
- §11：A 的 T1 失败则转 B（裸机 bootmgr，由 ABL 原样交接 Android）。

## 对本项目的含义

1. **当前绑定现状**：设备 `boot_a` 仍是 EZHY-010 v4（kShimC + 内层 UniXNU），测试镜像 `ezhy-011-*` 是 single BootShim 镜像（BootShim 0x150 B + 3 MiB FD + UNXNFAT1 69.5 MB）。
2. **上游方案不能直接放进当前 BootShim**：当前 BootShim 只做 FD 复制与 UNXNRDK1 mailbox，没有 SDAM2 读取、没有 stock kernel 分支；必须改造 BootShim 和打包布局。
3. **需要新增的内容**：
   - 在 UniXNU 的菜单 Android 动作里移植 `ShengWarmRebootToHyperOs` 的 SDAM2/SPMI 写 magic 与 reset 路径（UEFI 代码）；或先保留菜单动作但用现有 kShimC 外层菜单作为中间层。
   - 在 single 镜像里额外放置 stock HyperOS 内核（当前只在 FAT 的 `Payloads/android.efi`）；让 BootShim 在 magic 匹配时直接跳该内核，且 176 MiB boot_a 预算要重新核算。
   - 保留 macOS 的 UEFI 分支、FD_BASE/FD_SIZE、UNXNRDK1 mailbox，不改变未命中 magic 时的原路径。
4. **验证顺序**：先离线构建，再用 `fastboot boot` 临时镜像验证 Android 与 macOS 两条路径；仍不刷写 `boot_a`。需要用户当轮授权。

## 参考链接（补充）

- Linux 5.15 EFI stub 入口：<https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/drivers/firmware/efi/libstub/efi-stub.c?h=v5.15>
- `efi_printk` / `LoadFile2`：<https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/drivers/firmware/efi/libstub/efi-stub-helper.c?h=v5.15>
- `ShengBootHyperOs` 相关行号（raw 文件）：`ShengWarmRebootToHyperOs` 约 175，`ShengBootHyperOs` 约 709，菜单 HyperOS 动作约 1725–1760。
