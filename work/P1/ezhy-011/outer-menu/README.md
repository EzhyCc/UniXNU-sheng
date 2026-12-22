# EZHY-011 幻梦外层启动菜单

基线为已实测双系统的 v4 7150f4fb…，运行时源码为 kShimC 1a7620e。菜单来自 zus12873/SharkyWoA-UEFI-sheng c4ff4a31177b2b5e5c77c966c9c97051959cd297 的 Include/SharkyBootMenu*.h，沿用文件中的 MIT SPDX 声明和署名。移植范围在独立 kShimC 检出，子页继续用原 LVGL。主菜单沿用原选择索引、按键、倒计时和清理流程，使用幻梦渲染器直接绘制。固件、系统载荷与 manifest 位于原位置。

为适配 4 MiB 槽，主屏背景从 610×406 平均缩小到 305×203，子页原 JPEG 改为 640 像素长边、质量 55，LVGL 每块双缓冲改为 8 行。移植版页脚提示音量键与电源键。WSL 构建入口为 /root/ezhy011-outer-menu/buildsrc，执行 scripts/build_runtime.sh config/sheng_defconfig out/huanmeng。CrDK 补丁在 Linux 构建副本中转 LF 后通过既有哈希检查。build.log、configure.log 和 validation.json 记录构建结果。runtime.bin 为 4194304 B，链接布局余 85696 B。

Windows 运行 python pack.py 生成独立候选。verification.json 记录全文件回读、manifest、四个原始载荷 SHA-256，范围 [48107520, 52301824) 为唯一可变化的 4 MiB。renderer-check.log 为 ASan/UBSan 宿主渲染检查，覆盖两种 32 位像素排列、焦点、倒计时和 stride。原有 v4 镜像可作为回退。候选尚未真机测试。
