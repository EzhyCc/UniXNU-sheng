# kShimC Android + macOS 双系统构建与当前状态（2026-12-15 13:00）

本目录由 DSH 生成，使用现有 P1 的 16GB/1TB 构建物，不重编 XNU。

## 产物

| 文件 | 大小 | SHA256 |
|---|---:|---|
| `single-macos-16g-455g.img` | 86,593,536 | `a806e0a285ec47d12529c995fba7ed8ac208e69209d8661074b498b32e8ed8eb` |
| `boot_a-kShimC-android-macos-16g-455g.img` | 141,176,832 | `d26969817aae1cf81508e57265579da8f02f238a75c4a5e25f2dc4923e10887d` |

`boot_a` 最终镜像 SHA256 对应清单见 `boot_a-kShimC-android-macos-16g-455g.img.json`。实际使用的、包含 macOS 标签补丁与 20/16 对齐修正的 packer 脚本另存为 `make_boot.py.patched`。

## 输入

- `work/P1/memory16/candidate14-high/boot-loader-v4.img`：已实机验证 15.22 GiB 的高 bank UEFI loader，kernel 为 gzip 的 BootShim + `SILICIUM_UEFI.fd`，附 DTB，ramdisk 为空。
  - 内嵌 FD SHA256：`a5dd57310b876dc4a362aefd02847e5ca187ec28b34ef816daa6ac486c57caaf`。
  - UEFI ARM64 text_offset：`0xa7100000`。
- `work/P1/1tb/build/new.rd`：P1 1TB/455G 的 UNXNFAT1 ramdisk，85,399,560 B，SHA256 `787d76b324b108c1dc7ceb49ae4a23e3978a4d2f44622b978cfeac024661fa72`；内含 kernel Data UUID `AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0`、455G seed、`macos` rootlayout 内核。
- `C:\SGL\rom-os4\boot.img`：HyperOS 4 线刷包原厂 boot，作为 Android 基础 kernel。
- kShimC `prebuilt/sheng-runtime.bin` 4 MiB 与 `prebuilt/windows/MultiBootKernelPatcher.exe`。

## 构建

1. 用 `make_single_boot.py` 把 P1 boot-loader 的 UEFI kernel 与 `new.rd` 合成单系统 boot v4；保留 v4 header、DTB 和 boot args `udmabuf.size_limit_mb=256`。
2. 给 kShimC `packer/make_boot.py` 应用 mi6spro 的 `0001-make-boot-label-macos.patch`，并作两项必要对齐修正：
   - Image-01（macOS/UEFI）`Align = 20`（1 MiB）；
   - Image-03（initrd）`Align = 16`（64 KiB）。
   - 原因：UEFI text_offset `0xa7100000` 在 1 MiB 下 residue 为 0，在 2 MiB 下 residue 为 0x100000；保留 `Align = 21` 时 Windows packer 报 `cannot satisfy Linux Image alignment`。
3. 使用 `make_boot.py --stock-boot os4-stock-boot.img --distro-boot single-macos-16g-455g.img --runtime sheng-runtime.bin --packer MultiBootKernelPatcher.exe --bootargs udmabuf.size_limit_mb=256 --default android --timeout-ms 5000 --partition-size 184549376`。
4. 独立验证：`bootimg.parse` + `manifest.parse` 得 Android/macOS/sheng-dtb/initrd/Attached Shim 五项；initrd magic UNXNFAT1；DTB `kshim,initrd-entry=3`；boot args 保留；最终大小 141,176,832 B，低于 176 MiB 上限 43,372,544 B。

## 设备操作记录

- 11:52 全量刷回 HyperOS 4，11:59 启动成功。
- 12:20 通过 TWRP sgdisk 建立 A 方案 GPT：userdata 3,094,592..123,528,186（约 459.42 GiB），macos 123,528,187..257,745,914（512 GiB），其余分区不变。
- 12:50–13:00 将 `work/P1/1tb/userdata-root.img`（17,466,130,432 B，SHA256 `221d18c76ccd6bcc0ec9141508ef109a254783d029b04e3401993450440ccc7a`）按 256 MiB sparse slices 刷入 macos：66/66 OK，raw 16082.7 MiB，476.7 s。
- 13:00 `fastboot flash boot_a boot_a-kShimC-android-macos-16g-455g.img` 成功（141,176,832 B）。
- 当前：设备仍在 Fastboot；`current-slot=a`；`slot-unbootable:a=no`；`slot-successful:a=no`（刷新 boot_a 后的正常失效标志，首次成功启动后恢复）；`boot_b` 仍是原厂 OS4；`recovery_a/b` 是 TWRP；macos 已刷 root 镜像但 **Data 尚未初始化**。
- 13:03 用户执行重启后设备回到 Fastboot，仍为 `slot-unbootable:a=no`、`slot-successful:a=no`。第一次启动尝试未成功；尚未确认是否显示过 kShimC/UniXNU 菜单。当前镜像不应标记为已验证。
- 13:10 用户确认外层 kShimC 菜单与 UniXNU 内层菜单均出现；选择 Boot 或 Initialize macOS Data and boot 都会回到 Fastboot。kShimC runtime、UEFI 和 initrd 菜单路径已启动，问题在 XNU/root 启动阶段；尚未确认是否有 XNU verbose 输出。待做直接单系统 `fastboot boot single-macos-16g-455g.img` 的隔离测试。
- 13:11–13:20 隔离测试未通过：`single-macos-16g-455g.img`（v4）直启显示 UniXNU built-in configuration / `no boot entry found`；另做 v0 镜像 `single-macos-16g-455g-v0.img`（SHA256 `66b8ad66aba82d1816d6a33675562a2b8aa24adea72e96aac65f41df4d2d1ad0`）`fastboot boot` 后回到 Fastboot且屏幕黑。单系统直启路径没有把 payload RAM disk 交给 UEFI，暂不能判断 XNU/root。
- 13:22 已刷回原厂 `boot_a-stock-OS4.img` 并重启以恢复系统；kShimC boot_a 镜像、macos 根镜像和 GPT 布局均保留，**kShimC 组合尚未验证**。
- 13:35 HyperOS 4 界面恢复；因 12:25 重分区已擦除 userdata/metadata，进入初始设置并要求重新激活。恢复原厂 boot_a 没有再擦 userdata。后续测试不得触碰 userdata/metadata或全量刷写；当前设备 boot_a 为原厂 OS4，kShimC 待后续测试。
- 13:34 已构建默认 9 GiB memory ADT 候选（替换 P1 14 GiB 窗口，其余代码不变），详见 `CANDIDATE-9G.md`。当前设备处于 Android OS4、boot_a 为原厂；候选尚未写入，待进入 Fastboot 后测试。
- `slot-successful:a=no` 不是安装失败；不要据此判断 unbootable。

## 首次启动要求

- 目前尚未尝试启动。
- 外层 kShimC 菜单默认 Android、5 秒超时；第一项 Android，第二项 macOS。
- 内层 UniXNU 菜单默认 xnu、3 秒超时；由于 macos 是新建分区，首次需要选第二项 `Initialize macOS Data and boot` 并确认（Data 尚未初始化）。完成后再用第一项 Boot。
- 外层菜单选中 macOS 后，UID 会启动 UEFI 并显示内层菜单；内核通过 AC9C Data seed 建立 455 GiB Data 卷。

## 回退

- 原厂 boot_a：`C:\SGL\hyperos4-flash\backup-20261215\boot_a-stock-OS4.img`，SHA256 `0291e3615a265407c4018837bfa2ee16cfba67f92a2fc57c9a37b31522e6415e`。
- 原厂 GPT/关键分区：`C:\SGL\hyperos4-flash\backup-20261215\`，包括 `gpt-backup.bin`、`gpt-head-1MiB.bin`、`gpt-tail-1MiB.bin`。
- 回到原厂 Android 启动：`fastboot flash boot_a boot_a-stock-OS4.img`；如果确认不需要 macOS 分区，再恢复原 GPT 并擦除相应区域。
- 新的 GPT 布局备份：`gpt-two-system.bin`；后续若重写 GPT，应重新确认备份内容。

## 未验证

- 尚未首次启动 kShimC；菜单/DTB/UEFI/高 bank 内存组合、Data 初始化、触控/显示/GPU/音频/Wi-Fi/USB 均未在本组合上验收。
- 当前没有可用的 macOS 或 Wi-Fi 环境；设备不可用于 Wi-Fi 测量。
- 选择 Install 会重建 Data，已经是用户授权的数据丢失；首次操作前避免误选之后再次 Install。
