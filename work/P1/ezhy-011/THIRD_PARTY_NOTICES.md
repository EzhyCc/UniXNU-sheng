# 第三方代码与许可说明

本目录是项目归档，包含来自多个上游的代码片段、适配补丁和工具脚本。各文件保留原作者署名与许可证声明；上游权利归其原作者所有。

## kShimC / kShimC4sheng-3OS

- 仓库：<https://github.com/KuriyamaMirai08/kShimC4sheng-3OS>
- 基线提交：`1a7620e`（提交说明注明基于 `tc1911/kShimC4sheng` 的 `7aafa11`）
- 许可：GNU General Public License v3.0。`outer-menu/source/LICENSE` 为该项目的 LICENSE 原文。
- 本目录包含对 kShimC 的本地适配（外层菜单接入幻梦渲染器、缓冲/纹理调整等）。相关修改文件位于 `outer-menu/source-overlay/`，须连同 GPL-3.0 许可和上游署名一并分发。

## SharkyBootMenu / 幻梦菜单渲染器

- 仓库：<https://github.com/zus12873/SharkyWoA-UEFI-sheng>
- 参考提交：`c4ff4a31177b2b5e5c77c966c9c97051959cd297`（卡片渲染与背景、品牌、字体头文件）；早期中文卡片版本参考 `c5d1c51333ed83470733cd98a04d8db25a2e762a`。
- 许可：文件头标注 `SPDX-License-Identifier: MIT`。本目录保留了 `SharkyBootMenu.h`、`SharkyBootMenuFont.h`、`SharkyBootMenuBg.h`、`SharkyBootMenuBrand.h`、`huanmeng_menu.h` 等原文件头。
- 字体图集由上游生成，原字体权利归各自权利人；本归档不修改其声明。

## HyperOS 原厂镜像与启动材料

- 本目录不包含澎湃 OS / Android 原厂 boot 镜像、内核镜像或固件包正文，只保留项目自有的选择器、复位应用和相关脚本。
- `HyperOsReset.efi`、`BootShim.Dualboot.bin`、`NativeSelector.bin` 等小文件由项目脚本生成或来自同机型上游公开实现；其署名和许可按原始来源保留。

## 其他

- `outer-menu/source/packer/` 为从 kShimC 树中取出的打包工具最小集合，许可同 kShimC（GPL-3.0）。
- 项目自有脚本和记录的作者为项目协同开发者（用户、Codex、DSH 等）；它们服务于本项目，不改变任何上游代码的许可与版权归属。
