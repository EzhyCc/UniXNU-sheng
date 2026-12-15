# PR #183 / GPU 性能协作交接

时间：2026-12-15 23:53（Asia/Shanghai）  
主责交接：DSH；希望协助：WorkBuddy、豆包（编号待认领，避免覆盖已有 EZHY-003/004 工作）

## 1. 目标和边界

目标：在小米 Pad 6S Pro（sheng，SM8550，16GB，1TB）上继续推进 PR #183 的 GPU/显示/功耗代码，解决当前 macOS 27.3 下「系统设置页面都卡」的 GPU/图形性能问题。

用户约束：

- 内存/存储配置必须以 P1 为准：14G UEFI window、16GB highbank、48 页内核、`data_gib=455`、`macos` 分区、旧 root objects。
- 当前可启动的 kShimC 镜像、旧 root、Android `userdata` 不得被覆盖。
- `gpu-bundle-system=1` 不启用。项目 device-records 记录它会触发 IOGPU trusted-bundle 拒绝、WindowServer 无 Metal 设备并在 `WSSystemCanCompositeWithMetal` 中止；当前 P1 为 0，Metal/AGX 正常。
- 用户要求 PR #183 以作者稳定版本为目标；当前 hybrid 只是可测候选，不是全量 PR。

## 2. 当前设备状态（最后已知）

- 设备仍在运行原来的 P1 kShimC 快速菜单镜像；**hybrid 镜像尚未刷入、尚未真机测试**。
- 当前 `boot_a`（最后已知）：`boot_a-kShimC-android-macos-fastmenu.img`
  - SHA256 `7e68cac62f4488e0b5a7f7dcaec7360d0f16579af4b403bbf4b6181d3cb80a59`
- `vendor_boot_a`：原厂 OS4 备份
- 旧 root：`C:\SGL\快速访问\Documents\deepseek-harness\default-workspace\root-extract\userdata-root.img`
  - SHA256 `35b1c581c7074c626b4b3750af93901a988425e42671f1aaeafd7fd6e13de199`
- Android `userdata` 保留；当前 macOS 27.3 Beta（26C5035r），内存 14.96 GB，Data 总容量 488.55 GB（455 GiB）
- GPU 已由 ioreg 确认：`AGXAccelerator`、`MetalPluginName=NativeAdrenoMetal`、WindowServer 有 `AGXDeviceUserClient`
- SSH：`unixnu@<TABLET_LAN_IP>`，凭据由用户/设备本地提供，不提交仓库；`C:\SGL\mac_ssh.py` 已可用。

## 3. 已构建的 hybrid 候选

这不是 PR #183 全量原样版本。  
产物在 `C:\SGL\kshimc-build\`：

- `boot_a-kShimC-android-macos-pr183-hybrid.img`
  - 131,760,128 B
  - SHA256 `ff929286a0f41f7ad276c62c73598620c8d968e123c3b437df1b9af41ea6b3c0`
- `single-macos-pr183-hybrid.img`
  - 77,172,736 B
  - SHA256 `5742205368297256155e322a141ecc082aa39a8fe2320097703c90387632bfa4`
- `p1-acm-pr183.rd`：75,980,592 B，ramdisk SHA256 `7544ce0bbd5ceb20d76125ccd95296aad3c2bb599b9c33f38db835ee2f8a255c`

VM 侧内核：

- 原始构建 `kernel.macho`（prelinked）：SHA256 `a1c30a73fbdcca806bffb9572fdeac30e12f668a5c64489b196ece14daf5a3b3`
- 经 P1 entry-probe + source-crypto 封印：SHA256 `c34769e23fda20b66768c20a9d8af645583eae433b5ec0d92a6858101c627a0f`
- HMAC sidecar SHA256 `3363e0f921ebf554014ad6a2568041741bb86ea8dc4e720ac005973a3cb0b83c`
- 内核 Data UUID 为 `AC9C...`；沿用 P1 的 14G ADT、GPU addon、trustcache、455G seed 和内层菜单 timeout=1/default Boot。

构建入口（VM）：

```bash
source ~/.sheng-env.sh
export PATH="$HOME/tools/bin:$HOME/tools/python/bin:$HOME/tools/clang+llvm-20.1.8-x86_64-macos/bin:$PATH"
cd ~/unixnu-huanmeng/UniXNU
./unixnu build kernel \
  -D ~/pr183/p1merge \
  --out ~/unixnu-huanmeng/UniXNU/out \
  --os macos-27.3-26C5035r \
  --data-ramdisk ~/data-455.dbr \
  --kernelcache ~/unixnu-huanmeng/UniXNU/out/ipsw/26C5035r/kernelcache.decompressed
# 日志：/Users/ezhy/pr183-build.log
```

## 4. hybrid 实际包含/回退/桩

源码工作区：

- PR 原始 worktree：`/Users/ezhy/pr183/device-hm`，PR head `48e6ba4`，父基线官方 main `639d6a0`。
- P1 基座 + PR 合并 worktree：`/Users/ezhy/pr183/p1merge`。
- 当前设备未改；所有构建都在这两个 worktree/VM 中。

保留 P1 版本的文件（不是 PR 原版）：

- `package/TouchProbe.cpp`
- `package/WifiNet.cpp`
- `package/CpuFreqProbe.cpp`
- `package/CpuFreqSnapshot.h`
- `package/BootDiagExport.c`
- `package/BootWatchdogPolicy.c`（保留完整 `vmm-hide`、`ReportMemoryException` 禁用、`platform-sleep=1`、`gop-timed-present=1`，无 `gpu-bundle-system=1`）
- `package/BootReset.c`（含 bootreset clear patch）
- P1 board（含 PR 的 `0xd0000000:0x11000` 4KiB 低 DRAM 预留）

保留 P1 子模块/实现：`Ath12kWifi`、`QcaBluetooth`、`ShengUfs`、`ShengHidInput`、`ShengNovatekTouch`；`gpu-bundle-system=0`。

PR 新代码已编入：GPU IFPC/LLCC/DCVS、`GpuPowerProbe.cpp`、`GpuDcvsPolicy.h`、`GpuIfpc.h`、`GpuLlcc.h`、`ShengDisplayStandby`/`ShengPanelPower` 等显示待机代码。

为了在当前 P1 core 上完成链接，在 `p1merge/package/ShengSleep.cpp` 末尾加入了可选 hook stubs：

- `sheng_bright_save = 1`
- `sheng_sched_low_power = 0`
- `boot_reset_watchdog_sleep_suspend() -> -1`、`boot_reset_watchdog_sleep_resume()` no-op
- `sheng_touch_post_display_wake()` no-op
- `sheng_wifi_sleep_radio(int)` no-op
- `armcpu_sleep_register_deep(...) -> -1`

因此 hybrid 里 PR 的触摸唤醒、Wi-Fi sleep/M3、CPU 频率/功耗策略、部分 BootDiag 显示诊断、睡眠深睡链路都未完整工作。GPU IFPC/LLCC/DCVS 和显示待机代码虽然已编入，默认参数和实际效果仍待实测（PR 很多新功能是 opt-in）。

## 5. 已知阻塞：PR 全量合并与 P1 core 不一致

已观察到的直接编译/链接问题：

- PR `BootDiagExport.c` 调 9 参 `sheng_fairplay_diag_text`，P1 `FairPlayDiagExport.h` 是 4 参。
- 缺 `armcpu_sleep_register_deep`（PR 新增 ArmCpu PSCI deep-sleep API）。
- PR 新文件引用 `sheng_touch_post_display_wake`、`sheng_wifi_sleep_radio`、`boot_reset_watchdog_sleep_*`、`sheng_bright_save` 等 companion API。
- PR source 与 P1 submodule/package 版本不一致（Ath12kWifi 的 `pci_mrrs`/AWDL、P1-only Audio/BT/Keyboard/FairPlay/Devauth/Scm 等）。
- PR 三分支官方 main 基线与 P1 huanmeng 分支不是同一套 core；需要对齐 PR 所需 `UniXNU` core/companion 版本后，才能做真正的全量稳定版本。

## 6. 希望 WorkBuddy 协助

1. 对当前 P1 基线做 GPU/CPU 性能基线：打开系统设置、切换页面、Safari/终端等场景，记录 WindowServer/CPU/GPU 数据、`ioreg`、日志；区分 CPU 调度、Metal 插件、LLCC/IFPC 的影响。
2. 检查 hybrid 里的 PR GPU 新代码默认是否真正启用，列出 `gpu-ifpc`、`gpu-llcc`、`gpu-dcvs` 等选项的实际值和影响；给出最小 A/B 参数建议。
3. 评估 `gpu-bundle-system=0` 与 PR 的 GPU bundle 路径逻辑，避免 Metal 设备丢失。
4. 帮助设计和记录「P1 vs hybrid」可重复对比步骤；不要改当前可启动镜像。

## 7. 希望豆包协助

1. 只读分析 PR #183 `48e6ba4` 与 P1 基线的 core/companion 差异，找出作者真正稳定测试所需的 `UniXNU` core、ArmCpu、GopFramebuffer、Ath12kWifi、ShengUfs 等版本。
2. 产出「PR 全量代码 + P1 16GB/14G/455G/旧 root」的最小合并方案；区分必须移植的 API 与可选的默认关闭功能。
3. 优先解决 `armcpu_sleep_register_deep`、`sheng_fairplay_diag_text` 9 参、以及 P1-only 函数/子模块版本冲突；不要直接覆盖当前 P1 可启动镜像。
4. 若需要输入文件，使用本文件列出的 VM worktree 和主机镜像，不要索取旧的 root。

## 8. 首次刷机测试/回退（待用户进 Fastboot）

用户明确进入 Fastboot 后才执行：

```powershell
fastboot -s d48878fe flash boot_a C:\SGL\kshimc-build\boot_a-kShimC-android-macos-pr183-hybrid.img
fastboot -s d48878fe reboot
```

- 只刷 `boot_a`；`vendor_boot_a` 保持原厂 OS4，不动 Android `userdata`/旧 root。
- 外层 kShimC 选择 macOS；内层 1 秒默认 Boot；不要选 Initialize。
- 回退到当前可启动镜像：
  - 刷回 `boot_a-kShimC-android-macos-fastmenu.img`（SHA `7e68...`），或按需要恢复当前 P1 直接链；旧 root 不动。
- 测试通过标准：进入 macOS、内存约 15GB/Data 488.55GB、iorg 仍有 AGX/Metal、WindowServer 正常、触控/声音/重启正常；然后才判断 GPU 性能是否改善。

## 9. 相关文件

- `work/P1/1tb/PROGRESS.md`：详细时间线、构建记录、hybrid 说明
- `docs/TASKS.md`：共享任务池
- `docs/HANDOFF.md`：共享交接
- `work/P1/1tb/`：P1 宿主构建脚本/内核包
- `C:\SGL\kshimc-build\`：kShimC 镜像和打包脚本
- `C:\SGL\mac_ssh.py`：平板 SSH 辅助脚本
