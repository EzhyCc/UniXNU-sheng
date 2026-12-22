# EZHY-011 菜单前诊断

仅用作已开验证的 378121b2 路线对照。未复现 9a3e5aa3 的不同启动链。USB Fastboot 的 Booting OKAY 不等于固件已进入 SEC。手机横屏 60 fps 拍全屏，从发出临时启动命令之前拍到菜单或首次重启。无需触碰分区。视频请保留原分辨率。

|标记|位置及意义|
|---|---|
|01 白条|BootShim 入口，顶端 64 行，约半秒，参考 BootShimProbe.S，不触发主动重启|
|EZHY 02 SEC|PlatformInitialize 入口，DEBUG 帧缓冲文字|
|EZHY 03 MEM|ShengPrepareMemoryMap 返回；不保证映射正确|
|EZHY 04 DXE|ShengBootGuardDxe 检查频率和看门狗状态之后|
|05 五块白色方块|UniXNU 图形界面初始化后，左上角，约 0.8 秒|
|06 MENU|中文菜单倒计时状态行，按键后可能消失|

02–04 延长约 1/3 秒。依赖面板扫描和固件日志可用。若后一个标记出现，前一标记未见不能算作中断。诊断会改变时序；不能从静态 Logo 推断复位原因。未收集持久化日志。第一轮进菜单按 Esc 暂停，不用选 HyperOS。若自动选择则原有认证提示仍有效。

WSL root 在 cards 中 unshare -m bash early-build.sh，再从 /root/sheng/ezhy-010 运行 python3 -B ../shared/work/P1/ezhy-011/cards/early-pack.py。沿用 auth-build.sh 的独立 overlay 基线、原厂内核和原启动验证。检查最终安全模块与 auth.U0UtzQ 的 SecurityStubDxe.efi 一致。