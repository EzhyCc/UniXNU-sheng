# 1 TB macOS 分区 — 进度记录

更新时间：2026-12-15 13:00（Asia/Shanghai）

## 当前状态（覆盖下方历史）

- **1TB 自安装 GPT / 多次刷 `vendor_boot_a` 路线已终止**；下方“已完成”（旧 L35-L47）是历史记录，不代表当前设备状态。
- 2026-12-15 11:52 已用 `Cream_SHENG_OS4.0.0.24_f19c76d858_17.0` 全量刷回 HyperOS 4（Android 16）：两个槽位的 boot/init_boot/vendor_boot/recovery 等固件和 super 全部刷写成功，`metadata`/`userdata`/`frp` 已擦除，`set_active a` 后 11:59 用户确认正常进入 HyperOS 4。
- 12:00 用户手动进入 **Fastboot**（不是安装失败）：`product=sheng`、`current-slot=a`、`unlocked=yes`、`slot-successful:a=yes`、`slot-successful:b=no`、`is-userspace=no`；`userdata` 为原厂 `0xF2DABBB000`（971.42 GiB），`super` 为 `0x2C0000000`；GPT 仍是原厂表。
- 已选择 **A：Android + macOS 双系统**。12:20 通过临时 TWRP 的 `sgdisk` 写入新 GPT（其他分区不变）：
  - `userdata` #29：`3,094,592..123,528,186`（120,433,595 sectors，约 459.42 GiB），保留原 type GUID 和 unique GUID，名称 `userdata`；
  - `macos` #30：`123,528,187..257,745,914`（134,217,728 sectors，512 GiB），APFS type GUID，名称 `macos`。
  - `sgdisk --verify` 为 no problems；重启到 Fastboot 后 `partition-size:macos=0x8000000000`、`partition-size:userdata=0x72DABBB000`。**没有 `linux` 分区。**
- 已擦除新的 `userdata` 与 `metadata`；`boot_a` 仍是在 HyperOS 4 原厂内核，`macos` 分区刚创建且为空（未刷 macOS root/Data）。当前设备停在 Fastboot；**不要用于 Wi-Fi 测试**，接下来走 `mi6spro`/`kShimC` 的 boot_a 与 Data 安装。
- TWRP 临时启动后已 `reboot bootloader` 回到 Fastboot；当前不是 TWRP 界面。
- 已准备临时 TWRP：`C:\SGL\hyperos4-flash\twrp-sheng.img`，100 MiB，SHA256 `e49349c89ace199c2543cba20edfa5cdcd823fa2bcf42e293eb50bbcaa8c6206`。
- 12:09 已执行 `fastboot boot twrp-sheng.img`（临时内存启动，未写任何分区），命令返回 `Booting OKAY`；系统一度在 fastboot 侧显示 `recovery`，ADB 尚未枚举。12:12 用户确认屏幕为 TWRP 界面，ADB 已连接，TWRP shell 为 `uid=0(root)`，`sgdisk --print /dev/block/sda` 可读。
- 已确认 OS4 线刷包内的 `firmware-update/recovery.img` 本身就是 TWRP（SHA256 与下载的 TWRP 相同：`e49349c89ace199c2543cba20edfa5cdcd823fa2bcf42e293eb50bbcaa8c6206`）；因此 `recovery_a/b` 当前是 TWRP，不是原厂 recovery。
- 已备份 GPT 与 boot 关键分区到 `C:\SGL\hyperos4-flash\backup-20261215\`（manifest.json 有大小/SHA256）：原先的 GPT `sgdisk --backup` + 首/尾 1 MiB + `boot_a/b`、`vendor_boot_a/b`、`recovery_a/b`；修改后的 GPT 另存为 `gpt-two-system.bin`。
- HyperOS 4 线刷包的 `boot.img` 保留，作为后续 kShimC `boot_a` 的原厂内核输入。12:30 Reims-Go `macos-build` VM 已启动并登录桌面，SSH `127.0.0.1:2222` 已恢复；WSL 仍停止。日志见 `C:\SGL\hyperos4-flash\flash-hyperos4-20261215.log`。
- 12:40–12:50 已用 **现有 P1 16GB/1TB 构建物** 完成 kShimC 双系统打包（未重编内核）：
  - 取 `work/P1/memory16/candidate14-high/boot-loader-v4.img` 的 kernel（gzip 的 BootShim + `SILICIUM_UEFI.fd`，FD SHA256 `a5dd5731...`，空 ramdisk）和 DTB；UEFI text_offset `0xa7100000`。
  - 取 `work/P1/1tb/build/new.rd`（85,399,560 B，UNXNFAT1，455G seed，kernel Data UUID AC9C...）作 ramdisk；DTB bootargs 为 `udmabuf.size_limit_mb=256`。
  - 生成 `C:\SGL\kshimc-build\single-macos-16g-455g.img`（86,593,536 B，SHA256 `a806e0a285ec47d12529c995fba7ed8ac208e69209d8661074b498b32e8ed8eb`）。
  - kShimC `packer/make_boot.py` 应用 mi6spro `macos` 标签补丁，并对 UEFI 条目把 Align 从 21 改为 **20**、initrd 从 12 改为 **16**（UEFI text_offset 低 1MiB 非零，Align=21 时 packer 报 cannot satisfy Linux Image alignment）；使用 `prebuilt/sheng-runtime.bin` 和 Windows `MultiBootKernelPatcher.exe`。
  - 生成 `C:\SGL\kshimc-build\boot_a-kShimC-android-macos-16g-455g.img`：141,176,832 B，SHA256 `d26969817aae1cf81508e57265579da8f02f238a75c4a5e25f2dc4923e10887d`；manifest 条目 Android / macOS / sheng-dtb / initrd / Attached Shim；在 176 MiB 限制内。`boot_a` 尚未刷入。
- 12:50–13:00 已把 `work/P1/1tb/userdata-root.img`（17,466,130,432 B，SHA256 `221d18c7...`，512 GiB 根镜像）用 256 MiB sparse slices 刷入 `macos` 分区：66/66 OK，raw 16082.7 MiB、fill0 574.3 MiB、476.7 s；日志 `C:\SGL\kshimc-build\root-flash.log`。
- 13:00 `fastboot flash boot_a` 写入 `C:\SGL\kshimc-build\boot_a-kShimC-android-macos-16g-455g.img` 成功（141,176,832 B）。设备仍在 **Fastboot**；`current-slot=a`，`boot_b` 仍是原厂 OS4，`recovery_a/b` 是 TWRP。**刚刷 `boot_a` 后 `slot-successful:a:no` 是正常的槽位失效标志，未变为 `unbootable`；首次成功启动后会恢复 yes。** 尚未做首次启动，`macos` 的 Data 尚未初始化；首次进入 macOS 需要在 UniXNU 菜单选择 `Initialize macOS Data and boot`（会清空/重建 Data）。当前没有可用的 macOS/Wi-Fi 环境。
- 13:03 用户报告 `fastboot reboot` 后设备回到 **Fastboot**；只读核对仍为 `current-slot=a`、`slot-unbootable:a=no`、`slot-successful:a=no`。第一次启动尝试尚未成功；目前不知道屏幕是否显示过 kShimC 外层菜单或 UniXNU 内层菜单，待用户补充。当前不要把本镜像标为已验证，也不要用于 Wi-Fi。
- 13:10 用户确认：kShimC 外层菜单已走通并进入 UniXNU 内层菜单（可见 Boot 与 Initialize macOS Data and boot）；选择这两项都会回到 Fastboot。说明 kShimC runtime、UEFI 和 initrd 菜单路径已启动，失败发生在 XNU/root 启动阶段；尚未知是否有 XNU verbose 输出。下一步用 `fastboot boot single-macos-16g-455g.img` 做绕过 kShimC 的单系统隔离测试。
- 13:11–13:20 隔离测试未通过：`fastboot boot single-macos-16g-455g.img`（v4）只到 UniXNU built-in configuration 并显示 `no boot entry found`；另做 v0 单系统镜像（`single-macos-16g-455g-v0.img`，SHA256 `66b8ad66...`）`fastboot boot` 后主机看到设备回到 Fastboot，用户屏幕为黑屏。v0/v4 单系统直启路径未把 payload RAM disk 交给 UEFI，暂不能判断 XNU/root。
- 13:22 为恢复可见系统，已把 `C:\SGL\hyperos4-flash\backup-20261215\boot_a-stock-OS4.img` 刷回 `boot_a` 并 `fastboot reboot`；35 秒后主机既无 Fastboot 也无 ADB，系统/屏幕状态待用户确认。kShimC boot_a 镜像、`macos` 根镜像和 GPT 布局都保留；本次未刷 boot_b/vendor_boot。kShimC 组合**尚未验证**。
- 13:35 用户确认 HyperOS 4 界面恢复并可启动。由于 12:25 重分区时已擦除 userdata/metadata，启动进入初始设置并要求重新激活；这是那次分区授权的后果，恢复原厂 boot_a 这一步没有再擦 userdata。当前 `boot_a` 是原厂 OS4，用户刚开始重新设置 Android；后续测试不得触碰 userdata/metadata，不做全量刷写。kShimC 镜像和 macos 根镜像仍保留，等待离线修复或用户确认后再测试。
- 13:40 用户设置完成。构建并测试默认 9 GiB ADT 候选（`boot_a-kShimC-android-macos-9g.img`）：只刷 `boot_a`，重启后仍回 Fastboot；9 GiB 窗口调整未解决。已把用户刚设置的 Android 保留。
- 13:42 为隔离 root/kernel 与 kShimC 兼容性，临时把 P1 直启链刷到 slot a：`boot_a=candidate14-high/boot-loader-v4.img`，`vendor_boot_a/vendor_boot=vendor_boot-1tb-455g.img`（14 GiB ADT、P1 1TB seed）。设备当前在 Fastboot，未重启；**userdata 未擦**。下一步选择 Initialize 验证该 root/kernel；如果直启链也失败，则需重建 kernel/ADT/UEFI；如果成功，则转向修复 kShimC UEFI/handoff。
- 13:48 用户启动 P1 直启链，选择 Initialize 后仍回 Fastboot，并提供 XNU verbose 截图 `work/P1/1tb/kshimc/direct-chain-XNU-verbose.png`。日志显示 XNU 已启动，进入 AppleCredentialManager/CoreAnalytics 以及 `[power] platform request...` 阶段，说明不是 UEFI/kernel 加载失败；截图未包含最后错误行（末行不是 panic/root 错误），最终失败点待抓取。设备现在 Fastboot，direct-chain 仍在；userdata/Android 设置保留。
- 13:50 用户提供视频 `0404d6454b5cb9e0f3e730f4fb634d80.mp4`（10.56 s）。前 4 秒屏幕确认选择的是 `Initialize macOS Data and boot` 并进入确认页，随后 UniXNU/XNU verbose 日志滚动到 `AppleSEP.../LockCapsuleInterface...`、`AppleCredentialManager...` 等；视频在屏幕仍显示日志/随后黑屏时结束，没有录到回 Fastboot 的瞬间，也没有出现可见的 panic 行。选择本身已确认，下一步需要覆盖“确认后至 Fastboot”的最后画面（更长/更近的录像）来定位 root/Data/看门狗。
- 14:00–14:15 追加三次最低改动测试，均仍回 Fastboot：① XNU 参数加 `acm_fastsim=1`（ADT 根节点补 `SupportsSiriKey=0`），候选 `p1-vendor_boot-acm.img`，SHA256 `31cf7ab5c8acec6f65363e1f362f3a7d0efb443f50d9635942d268e13b16c86d`（不含看门狗版本为 `126680e5070bc373c3f78e1bfbbd3e66c88beb2becfc99ca576472abdac0ae4b`）；② UEFI menu timeout 30 s；③ 移除 `uefi-watchdog=1`。说明不是 12 分钟 SEP 等待，也不是普通的“干净重启写 Fastboot 标志”。
- 14:15 静态核验：1TB 内核 `findRootLayout` 反汇编在 GPT partition name 的 UTF-16 比较处确认目标为 `macos`；`p1.vroot` 三个条目的完整哈希分别等于 1TB `userdata-root.json` 的 OS/SystemOS/App SHA256；内核 Data UUID 为 `AC9C...`；1TB 内核 VROOTKEY 与已验证 candidate14/P0-07 内核相同。因此 GPT 名、rootlayout 目标、vroot 三卷、Data UUID/VROOTKEY **均一致**。剩余怀疑点为 1TB XNU 自身后续启动/首次 Data 挂载，或 P1 内核缺失的 mi6spro 补丁（bootreset/perf/ca-free-wakeup）；需要失败前最后日志或重建内核。当前载荷为 no-watchdog+acm+SiriKey 诊断版，设备在 Fastboot，userdata 保留。
- 18:25 新一轮 1080p 视频录到 32.76 s，最后日志在高分辨率下可读：`root preparation failed phase=1 window=0: nothing published`（随后 `[power] platform request 7/10/4`、黑屏、Fastboot）。这不是内存/UEFI/rootlayout 目标问题，而是 root/APFS 卷的 policy/发布失败。GitHub 上 xwsjjctz/UniXNU-NX769J 的 DEVICE-EVIDENCE 记录同一句 `root preparation failed phase=1 window=0`，其根因是 **policy table was empty**；下一次用 **owner-signed header policies + hash tables in the image** 后 `NativeUfs: published SystemOS and OS`。当前一直测试的是 **1TB/macOS 新分支**（P1 1TB kernel b38a + 新 512GiB root）；昨晚验证 15.22 GiB 的 candidate14-high 是 **旧 userdata 布局 + 旧 210G root**。旧 root 是否仍有备份待查；VM `~/1tb-backup-20261215` 只有 data-210.dbr/kernel，无 root image。下一步优先找到/使用旧 root image，或用 owner-signed policy 重新生成新 root；不再优先改内核/内存参数。相关链接：https://github.com/xwsjjctz/UniXNU-NX769J/blob/841a86ace1caa36c0528fbf6133df36acc41b516/docs/DEVICE-EVIDENCE.md 与 https://github.com/qiumochen/UniXNU-zizhan/blob/main/docs/progress/2026-10-30-root-and-autoloop.md。
- 18:45 用户纠正时间线：最后一次点亮是 12 月 15 日约 03:00，处理完 16G 内存 + 芯片显示之后；1TB + 双系统开始后从未点亮。18:48 找到并核对旧完整 root：`C:\SGL\快速访问\Documents\deepseek-harness\default-workspace\root-extract\userdata-root.img`，SHA256 `35b1c581c7074c626b4b3750af93901a988425e42671f1aaeafd7fd6e13de199`，`SHNGROOT` version 2 / 6 entries；有 `OS.vroot`、`SystemOS.vroot`、`App.vroot` 三个 owner-signed objects。新 512G root 为 version 1 / 3 entries、objects 为空。旧 root 的 OS/SystemOS/App 窗口哈希与新 root 完全相同。
- 18:50 将旧 root 刷入 macos 分区（66/66 slices OK），保留当前 Android userdata；使用当前 P1 1TB 直启链（P1 bootloader-v4 + 1TB b38a 内核、ADT 14G、acm_fastsim、SupportsSiriKey、无 uefi-watchdog、timeout 30、455G seed）。18:55 用户拍照确认进入 macOS 桌面：内存 15.21 GB，芯片 Qualcomm Snapdragon 8 Gen 2，macOS 27.3 Beta 26C5035r，Data 488.55 GB（455 GiB），内置 12 英寸 3048×2032 屏；证明 root preparer 失败是缺少旧 root 的 owner-signed objects，旧 root + 当前 1TB 内核可启动。
- 18:58 基于当前工作直启链载荷生成 kShimC 新组合：`single-macos-working.img` SHA256 `f7e5edcc80798c027d0d61f1dc33d55b1d552b12543c190eb72fdd5b505ff737`，`boot_a-kShimC-android-macos-working.img` SHA256 `b11e446b0d53a48c946cc20ec50fd3ecf7e8e4aa055fbb6fd724ea45fbbc6aee`（141,176,832 B）。尚未写入设备；当前设备运行 macOS 直启链。下一步在用户允许后进 Fastboot 刷 kShimC，外层默认 Android，选 macOS 后内层选 Boot（Data 已初始化，不要再选 Initialize），不擦 Android userdata。正常重启前补 bootreset patch；当前 no-watchdog 载荷可先作为验证。
- 19:00 用户实际使用后确认：声音、触控正常；GPU 栈已加载，`AGXAccelerator` matched，WindowServer/Finder/Safari 等有 AGXDeviceUserClient，`MetalPluginName=NativeAdrenoMetal`。GPU 基础路径已通；`gpu-bundle-system=1` 保持关闭。
- 19:10 已构建并刷入 UniXNU 内层菜单 1 秒自动 Boot 版本：`boot_a-kShimC-android-macos-fastmenu.img` SHA256 `7e68cac62f4488e0b5a7f7dcaec7360d0f16579af4b403bbf4b6181d3cb80a59`，内层 `timeout=1`、`default=xnu`；外层 kShimC 菜单仍 5 秒默认 Android。刷 `boot_a` 时同时恢复了原厂 `vendor_boot_a`。
- 19:20 用户反馈 **kShimC 外层菜单启动时间久，超过 20 秒**；当前功能可用，后续再做启动耗时优化（kShimC runtime/DTB/UEFI/打包链）。已登记到共享 `docs/TASKS.md`，当前轮不改动。
- 19:28 kShimC 双系统链实际启动进 macOS；用户截图显示 macOS 27.3 Beta、芯片 Qualcomm Snapdragon 8 Gen 2、内存 **14.96 GB**（此前 P1 直启链 15.21 GB）、Data 总容量 488.55 GB（455 GiB）。与直启链相比少约 0.25 GB，属于 kShimC 外层 runtime/菜单占用范围；仍远高于内存修复前，当前 kShimC 使用同一 P1 14G ADT/内核载荷。GPU 已由 ioreg 确认（AGXAccelerator/NativeAdrenoMetal/WindowServer AGXDeviceUserClient）。下一步补 bootreset patch 保证正常重启，再验证 Android 外层入口。
- 19:40 核对 bootreset：`device-hm/package/BootReset.c` 已经是 mi6spro 的 clear patch（`platform_halt_restart` 在 `kPERestartCPU/kPEHaltCPU` 调用 `boot_reset_clear_bootloader`，并保存 SPMI SDAM 通道），文件时间 2026-12-13 09:02；当前工作的 1TB 内核（b38a/f9a）编译于其后，因此 **bootreset 补丁已在当前内核里**，无需另补。当前 fastmenu/working kShimC 测试载荷只是之前诊断时移除了 `uefi-watchdog=1`；后续重新打包时会恢复 `uefi-watchdog=1`，bootreset 补丁会保证正常重启清标志。待用户同意后再做重启验证。
- 19:50 核对 PR #183 源码：PR head `48e6ba4` 的 `BootWatchdogPolicy.c` 相对官方 `main` 只新增 `gop-timed-present=1`（当前 P1 已有）；`gpu-bundle-system=1` 是官方 main 基线遗留，不是 PR 新增，而项目 device-records 明确记录它导致 IOGPU trusted-bundle 检查拒绝插件、WindowServer 无 Metal 设备并在 `WSSystemCanCompositeWithMetal` 中止，结论为保持关闭。当前 P1 BootWatchdog 无该项且 Metal/WindowServer 正常。按用户要求采用 PR 全量功能，仅保留 P1 内存/硬盘/旧 root 必要配置。
- 20:05 已开始 PR #183 合并候选：`~/pr183/device-hm`（48e6ba4）；复制 P1 `board.toml`（9G managed / 14G UEFI window、`data_gib=455`、macos-first 布局）、`package/BootReset.c`、`package/BootWatchdogPolicy.c`，应用 PR 的 `0xd0000000:0x11000` 4KiB 低 DRAM 预留；用 P1 `drivers/ShengUfs` 保留 `macos` 根目标与 GPT 逻辑。其余 PR 代码和子模块使用 PR head。构建命令：`./unixnu build kernel -D ~/pr183/device-hm --out ~/unixnu-huanmeng/UniXNU/out --os macos-27.3-26C5035r --data-ramdisk ~/data-455.dbr --kernelcache .../kernelcache.decompressed`，日志 `~/pr183-build.log`；设备未改动、未刷写。
- 20:10 首次构建在 `build-sheng-source-storage.py` 报 `llvm-objcopy not found on PATH`（临时 shell 未 source `.sheng-env.sh` 的 LLVM 路径）；已 source 环境并加入 `~/tools/clang+llvm-20.1.8-x86_64-macos/bin` 后重启构建，PID 45215。当前在 kernel 阶段（corecrypto 等 archives），等结果。
- 23:55 已刷入 `boot_a-kShimC-android-macos-pr183-hybrid.img`（`boot_a`，`vendor_boot_a` 原厂不动）并重启；用户报告设备**重复停留在 UniXNU 菜单，未进入 macOS**。hybrid 首次启动验证未通过；下一步先回退到 `boot_a-kShimC-android-macos-fastmenu.img`（SHA `7e68...`），并抓取选 Boot 后回到菜单前的屏幕/panic/日志。当前旧 root、Android userdata 未动。
- 21:40 PR #183 合并构建最终成功（P1 基座 + PR 新 GPU/显示代码，部分冲突文件使用 P1 版本并加入可选 companion hook stub）。内核：
  - 构建产物 `kernel.macho` SHA256 `a1c30a73fbdcca806bffb9572fdeac30e12f668a5c64489b196ece14daf5a3b3`，已含 Data UUID AC9C。
  - P1 `patch-xnu-entry-probe.py` + `seal-source-crypto-kernel.py` 后 sealed kernel SHA256 `c34769e23fda20b66768c20a9d8af645583eae433b5ec0d92a6858101c627a0f`，沿用 P1 `p1-acm-test.fat` 的 boot args、14G ADT、GPU addon、trustcache、455G seed；内层菜单 1s。
  - 已重建 `single-macos-pr183-hybrid.img`（SHA256 `5742205368297256155e322a141ecc082aa39a8fe2320097703c90387632bfa4`，77,172,736 B）和 `boot_a-kShimC-android-macos-pr183-hybrid.img`（SHA256 `ff929286a0f41f7ad276c62c73598620c8d968e123c3b437df1b9af41ea6b3c0`，131,760,128 B）。**尚未刷入设备。**
  - 注意：这不是 PR #183 全量的无修改版本。为在当前 P1 core/P1 兼容基座上链接，保留了 P1 的 `TouchProbe.cpp`、`WifiNet.cpp`、`CpuFreqProbe.cpp`/`CpuFreqSnapshot.h`、`BootDiagExport.c`，并加入 `sheng_sched_low_power`、`sheng_wifi_sleep_radio`、`sheng_touch_post_display_wake`、`boot_reset_watchdog_sleep_*`、`armcpu_sleep_register_deep` 等可选 hook stub；PR 新 GPU IFPC/LLCC/DCVS、显示待机等代码已编入。PR 分支本身与 P1 core 存在缺 companion API（例如 FairPlay 9 参 vs P1 4 参、ArmCpu deep-sleep）；要得到 PR 全量稳定构建需匹配 core/companion 版本，当前先在 P1 15GB/1TB 基座上做 GPU/显示候选验证。

## 历史：自安装 GPT 路线（已废弃）

| 项目 | 结果 |
|---|---|
| VM 访问 | Reims-Go QMP 截屏/按键 + 临时 sshd + 主机端口转发 `127.0.0.1:2222` |
| 备份 | 210G seed、旧 kernel、`board.toml`、`RootLayout.h` 备份到 VM `~/1tb-backup-20261215` |
| 455 GiB Data seed | AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0；21,905,568 B；SHA256 `5f011eac90370bb246b93103cb808077c21f048a0fb1969cbb356e840328123c`；主机副本 `data-455.dbr` |
| 配置修改 | `board.toml` 容量 512 GiB、macOS `data_gib=455`；`ShengUfs/RootLayout.h` 目标名 `userdata` → `macos` |
| 新 XNU | 已编译并 prelink；`b38a480f0615137ebc0e1c114f15736c5c793cd42ad015599803eeb253eb6402`；原始 kernel 仍含默认 Data UUID `79157BD4-...`，主机打包阶段改为 AC9C 并重封 HMAC |
| 根窗口镜像 | `userdata/userdata-root.img`，17,466,130,432 B（16.27 GiB），fit 512 GiB 分区；SHA256 `221d18c76ccd6bcc0ec9141508ef109a254783d029b04e3401993450440ccc7a` |
| 主机侧 vendor_boot 打包 | `build/vendor_boot-1tb-455g.img`，100,663,296 B，SHA256 `8bb3d856dba88a082160a45e34b6bb503e7d37ad9a2b2b90e4972c11b5bea94d`；最终 kernel `f9aaba9bc69feaa291294ae0d4150f568ec63c20c61f3c302c9173d7b9a8e1a1`；已加 `install` 初始化菜单、455G seed；ADT/vroot/GPU/trustcache 保留 |
| 疑似 EDL programmer | 从 Pad6SPro 降级包的 `xbl_s_devprg_ns.melf`（1,653,652 B）提取到 `pad6spro-stock/images/`；含 `devprg_entry.c` 和 UFS 代码，待验证是否可直接用于 EDL |

根窗口哈希：

- OS `40d8282eb8650da9b4d7437a981764c48d47ee4bdc5b8b362248f25ecbce0e70`
- SystemOS `14330ed990fe7022114b10718f4defe3049d49b6e5d52fd3ac71a487541cd1f3`
- App `797bb1e07e354e80e75d3be2658d8f586b343dbdc05cb93cb880e772ab0d23d1`

## 当前执行计划（2026-12-15）

- `userdata-root.img`（17,466,130,432 B）已下载到主机并核验 SHA256。
- 设备已由用户置于 Fastboot（serial `d48878fe`，slot `a`）；只做了只读 `getvar`。
- EDL：主机无管理员权限，`usbipd`/WinUSB 方案当前不可用；从原厂包提取了疑似 programmer `xbl_s_devprg_ns.melf`，暂不作为主路径。
- 主路径改为**内核内 GPT 自安装**：
  - 采用 `macos-first` GPT 候选（`macos` 3,094,592..137,312,319；`userdata` 137,312,320..257,745,914），保持 512 GiB / 459.42 GiB 的最终尺寸。
  - 内核启动时在 `NativeUfs::startRoot` 内比较实时 GPT 几何与候选，写入 primary LBA1..5 和 backup 区，校验失败则恢复旧 GPT；已存在候选则跳过。
  - 该方案可在当前 Fastboot 下先把根镜像写入当前 `userdata` 起点（将来 `macos` 起点），再由首启内核写 GPT。
  - 已构建成功的紧凑版自安装内核：raw SHA256 `709dd91f5ea5d3433a6dca2fcfa12335e588672e7574569e64baeb51e26247de`；主机侧重绑 UUID/entry-probe/HMAC 后最终内核 SHA256 `4de2432a2b5ae4bd48de047ff4ce563288d95c63a1c7cb2d2d7298b529c829c8`。
  - `build-writer/vendor_boot-1tb-455g.img` 已生成：SHA256 `4fbd46fbbf2cb27e99fa97118d41a99016403e0347ca51744475ab8ed99974da`，含 `install` 菜单项。
- 为释放主机内存，已停止 Reims-Go 的 `macos-build` VM 并关闭 WSL；内核与包均已保存在主机。
- Fastboot 直接刷 16.27 GiB 原始 root 镜像两次触发 `fastboot` 的 `std::bad_alloc`（即使释放 VM 内存、加 `-S` 仍失败）；改为 Android sparse 分两半流式刷入并均成功：
  - 后半 `root-half2.sparse.img`（DONT_CARE 前半 + RAW 后半）已写入当前 `userdata` 的后半偏移（log `device/flash-root-half2-20261215.log`）。
  - 前半 `root-half1.sparse.img` 已写入起点（log `device/flash-root-half1-sparse-20261215.log`）。
- 新 `vendor_boot` 已刷入 `vendor_boot_a`（log `device/flash-vendor_boot_1tb-20261215.log`）。当前 GPT 仍是原始表，新 GPT 将由首启内核写入。
- VM 因内存释放已停止；WSL 已关闭。`fastboot` 仍识别设备 `d48878fe`，当前槽 `a`，未重启。
- 【历史，已作废】此路线当时等待首启 UEFI 菜单；现行状态见文件顶部“2026-12-15 12:00 当前状态”。

- 00:35 更新当前问题：Safari 打开 `xfltd.org` 后整机卡死；已强制重启回 P1 fastmenu。SSH 恢复后采样显示 WindowServer 91.3% CPU，`sample WindowServer` 堆栈在 `CA::OGL::render_layers` ↔ `ImagingNode::render` ↔ `LayerNode::apply` 极深递归；Safari 13.7%、WebContent 22.3%。`pkill -x Safari` 后 WindowServer 0.7%，系统恢复。无 kernel panic；现场有 `spindump-2026-12-15-080914.ips` 和 `shutdown_stall_...075312`。此项作为 Safari/WindowServer CoreAnimation 问题单独跟踪，和 hybrid 内核启动失败分开；已写入 `docs/CURRENT_ISSUES_20261216.md`、`workbuddy/ISSUES_RESEARCH.md`，供 WorkBuddy 查上游。

- 00:50 EZHY-006 方案 A/B0 执行：B0 当前 bootargs 有 `ca-triple-buffer=1`、无 `vsync-fixed=1`。A1 已关闭 Safari 会话恢复并清 `OpenWindows`；A2/A3 通过 defaults 关闭 WebGL、GPU Process DOM/Canvas 后测试，apple.com 正常，但 xfltd 仍持续 65–85% WindowServer CPU；测试结束已回滚这些默认键。A4 用本地 watchdog 受控测试，未再完全卡死，但页面问题仍在，不能视为修复。B2 `ca-triple-buffer=0` 需用户当轮授权；记录 `work/P1/safari-hang/EXECUTION_20261216.md`。
