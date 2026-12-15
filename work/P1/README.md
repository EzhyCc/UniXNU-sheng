# 小米平板 6S Pro · P1 验证记录

## 2026-12-14 构建恢复与候选包

用户已确认充电达到 100%；低功耗模式及降低远程桌面编码负载后恢复，正常模式持续温控和重启后模式保持未验证。

VM 已安装源码编译的 DTC 1.7.2，以及静态链接 libfdt 的 fdtget、fdtput、fdtdump、fdtoverlay，位于 ~/tools/bin。~/.sheng-env.sh 已备份为 .sheng-env.sh.p1-backup，新增工具 PATH。修复下列源码脚本中硬编码 brew --prefix llvm 的查找方式，改用 PATH 中 llvm-objcopy 的目录，各自保留 .p1-backup：UniXNU/scripts/build-adreno740-accelerator.py、device-hm/scripts/build-gop-legacy-display-27.py、device-hm/scripts/build-ath12k-wifi.py。

VM 内核构建及预链接已成功，产物 out/sheng/macos-27.3-26C5035r/sheng_macos/kernel/kernel.macho，143966208 字节，SHA256 f1e3d87ac0ab421dd4f99ba5a0db121acda70136e66ce27537d66d5258eb84c2。副本位于 vm-results/kernel.macho。二进制符号 _bootstrap_pagetables=0xfffffff007ddb000、_avail_end=0xfffffff007e0b000，相差 196608 字节，即 48 个 4KiB 页。完整报告 vm-results/verification.json。

已生成 P1-01-Chip48-vendor_boot-39612E4C.img，100663296 字节，SHA256 92554526a6222097a834f093d0dc14f216280685bbb6bf9a2a05402148c08aca。菜单标题 P1-01 Chip48 K-39612E4C，保持 3 秒自动启动。修改为新内核和仅新增 product-soc-name 的 ADT；保留 P0-07 的 Data seed、vroot、gpuaddon 和 trustcache，打包脚本有逐字节断言。内核 Data UUID 适配现有 seed，并重算代码 HMAC。无分区刷写、无实机验证。

候选包仍保留 9GiB owned RAM 窗口，不能作为 16GB 修复完成证据。仍需实机固件内存范围、扩展映射稳定性验证、芯片显示实测，以及 Wi-Fi 吞吐、键盘/输入法、正常模式温控和存储布局核对。不得将 P1 标为全部完成。当前仅有 VM 操作授权；AGENTS.md 要求任何 fastboot flash 在执行当轮单独明确授权。

随后按用户指示完成了独立的 **14 GiB managed-window 离线候选**（EZHY-002-MEM14-OFFLINE-01）：重建 16 GiB 上限 UEFI loader、14 GiB ADT（floor `0x880000000`），复用本页 48 页内核，成对输出 boot v4 loader 与 vendor_boot；静态校验通过。详见 [memory16/REPORT.md](memory16/REPORT.md) 和 [memory16/candidate14/README.md](memory16/candidate14/README.md)。该候选不等于 v8，也不改变 P0-07 是唯一详细真机验证基线。

2026-12-15 用户授权后真机检验：第一轮 `candidate14` 能启动到 macOS 桌面但仅识别 11.22 GiB；根因是 UEFI memory map 把 16 GB bank 的补全上界截在 `0xb00000000`。将上界改为 `0xc00000000` 重建 loader 并只写 boot_a 后，真机“关于本机”显示 **15.22 GB**，`hw.memsize=16,344,924,160` B，`usable` 精确增加 4 GiB。证据见 [device-test-20261215/FLASH_LOG.md](memory16/device-test-20261215/FLASH_LOG.md) 与 [candidate14-high/README.md](memory16/candidate14-high/README.md)。正常重启、高内存压力与长期稳定性尚未验收。

基线为 P0-07，macOS 27.3，构建目标 26C5035r。用户已确认从桌面正常重启、无人干预进入桌面。此次未写入平板。

## 内核适配

从 Windows 保存的 P0-07 vendor_boot 镜像解包，读取默认启动项指向的 kernel.macho。文件长 143966208 字节，CRC32 为 BB001468，SHA-256 和包内记录一致。Mach-O 为 arm64e MH_FILESET，80 个 LC_FILESET_ENTRY 均指向 Mach-O 文件头，含 com.apple.kernel。完整清单在 [kernel.json](kernel.json)。这是包内结构检查，未进行运行时内核内存读取或逐核 PAC 测试。

[设备记录](https://github.com/zus12873/UniXNU-sheng/blob/25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116/porting.toml#L1770-L1780) 的 arm64e-os 验收目标是 iPadOS 26.5.2 23F84 和 SpringBoard。保留其 planned 状态。macOS 的 fileset 和桌面启动已有证据，不能据此将 iPadOS 或八核 PAC 标为完成。

## 驱动日用验收

| 项目 | 主机模型通过 | 平板实测待确认 |
|---|---:|---|
| Wi-Fi | 4 | 打开网页，睡眠唤醒后再加载 |
| 触摸和键盘 | 5 | 滑动、缩放、输入、触控板点击 |
| 音频 | 5 | 扬声器左右声道、录音回放 |
| 电池和电源 | 2 | 插拔充电器后供电状态更新 |
| 睡眠 | 1 | 苹果菜单睡眠，唤醒后画面和输入恢复 |
| 温控 | 2 | 日常负载观察异常发热、自动重启或降频，温控策略仍需传感器日志验证 |

## 复现与限制

WSL 下从 UniXNU 77b6ba9f91412f4956ebbbb089c567cbd88dbff8 与 device-hm 25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116 工作区读取。设备仓库已有本地改动，不能视为 VM 编译源码的逐字节副本。使用 python3 audit.py 复核包，bash recheck.sh 在临时目录复测。需保留 /root/sheng 的源码布局和相邻 P0-07 镜像。

[最终复测](recheck.3VJHQC/status.txt) 共 19 项通过，日志同目录。首轮原环境 10 项通过。隔离环境用 Clang，补齐头文件与驱动路径。[测试副本改动](host-only.diff) 包括直接调用 clang++、调整键盘模拟类型、让温控模拟服务释放对象、将音频命令缺失初始化项警告保留为警告。真实触摸固件测试跳过。未修改生产驱动。主机测试不能证明实机功能、驱动 ABI 兼容性或睡眠功耗。

## P0-07 用户实测更新

用户确认触屏滑动、扬声器、麦克风和合盖睡眠唤醒正常。键盘能输入，键位对应和输入源切换待复现。Wi-Fi 体验欠佳，尚缺同热点对照。充电疑似达不到满电，机身温烫，待记录供电来源、停充电量、充电上限与空闲负载。核对远端 huanmeng/main 为 25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116。以上实测更新优先于前表的待确认状态。
用户将 Wi-Fi 症状明确为网速慢。设备源码锁定 Ath12kWifi 9f32a5e，历史包含 WCN7850 数据路径优化 099f840。实机上下行吞吐量和对照设备基线待测。

## 充电实机诊断更新

用户第二次截图显示 battery pct=77 temp=3640 current=-43，charger fcc=0 auth=253c1f17 res=0，PD watts=120。按 ShengBattery.cpp 的位域解码，实际生效上限为 60%，charge_suspended_by_us=1，fault=0，smart_chg_mode=1，PMIC readback 低半字节为 2，input_suspend=0。此前手动上限读数为 0，源码中的自动温控旁路会在此条件下自行施加 60% 上限。当前 CPU/GPU 温度及策略退出条件尚缺实机数据。

## 充电与发热对照结果

最新用户截图显示 power_mode=1，电量 77%，battery ma=2003、temp=3660，charger fcc=14650、auth=1f07、res=0。auth 位域的 driver suspend=0、charge limit=0，充电恢复。CPU 当前 cpu0-2=65.0°C、cpu3-6=69.7°C、cpu7=70.5°C，GPU=64.6°C，明显低于此前 cpu7=95.5°C。此前进程采样 VTEncoderXPCService=129.4%、UURemoteServer=22.6%。用户执行低功耗并按建议调整远程控制后得到该截图，但截图无法独立确认远程服务是否完全退出。低功耗与负载改变同时发生，尚不能单独归因。满电及重启后模式保持待验证。
