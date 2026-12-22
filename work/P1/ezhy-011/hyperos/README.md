# EZHY-011 HyperOS Dualboot 方案

按同机型上游 SharkyWoA/UEFI-sheng 的做法：

- `HyperOsReset.efi`：UEFI 应用，经 SPMI Arbiter v7 写 PMK8550 SDAM2 `SHKY`（PPID 0x085，0x70..0x73），把 SDAM0 重启原因置 normal，清 SDI/TCSR，然后 PSCI 冷复位。
- `BootShim.Dualboot.S`：上游 MIT 源，加入 UniXNU `UNXNFAT1` 邮箱（`UNXNRDK1` → 0xA70FF000）。下次启动读 SDAM2 `SHKY`，匹配则清 magic 并直接跳 stock HyperOS 内核（保留 ABL x0..x3）；不匹配则把 UniXNU UEFI FD 复制到 0xA7100000 后跳 UEFI。
- `UNXNFAT1.rd`：基于 dsh-nosb 菜单 FAT，`android.efi` 已替换为 `HyperOsReset.efi`。
- 构建脚本：`build_shim.sh`、`build_reset.sh`、`build_rd.sh`、`build_image.sh`（WSL 内运行，使用 `work/P1/ezhy-010` 的工具链与 EDK2 头文件）。

## 产物与哈希

- Shim：`BootShim.Dualboot.bin`，664 B。
- `HyperOsReset.efi`：2048 B。
- `UNXNFAT1.rd`：92,114,936 B，SHA256 `6373da502c1432484e6290c31f37c642e75214d63385ecf9a61101b5dc84491d`。
- `ezhy-011-dualboot-offline.img`：142,708,736 B，SHA256 `9a3e5aa33a7583e81a4562d04eaff98a2d48f78f5c59eb3e69f2ea7be31051f7`。
- `ezhy-011-dualboot-gz-offline.img`：113,613,668 B，SHA256 `1ef771f2ff963b20c7fb5f7882187cc7570c1631a58093c99fcc559312b2a399`。

## 当前状态

两个镜像的 `fastboot boot` 都返回 `Failed to load/authenticate boot image: Load Error`；同一时刻已知能启动的 dsh-stage 92 MB 镜像同样报错。getvar：`slot-unbootable:a=no`、`slot-successful:a=no`、`slot-retry-count:a=0`。因此当前先要恢复 ABL 槽位状态；在获得授权后尝试 `fastboot set_active a` 或 `fastboot flash boot_a`。由于冷复位后需要持久化的 BootShim 读取 SDAM2 magic，最终必须刷入新的 boot_a 才能完成 HyperOS 闭环验证；本轮未刷写。

注意：`fastboot boot` 的临时镜像在冷复位后不保留 BootShim，若未刷入 boot_a，复位只能进入当前已刷写的 EZHY-010 v4（kShimC）链。
