# Codex 当前交接（2026-12-14）

## 下午 VM 已完成工作

已补齐 DTC/libfdt 工具并修复 3 个 LLVM 工具定位脚本；VM 的 macOS 27.3 内核构建和预链接成功。内核 `work/P1/vm-results/kernel.macho`，143,966,208 B，SHA256 `f1e3d87ac0ab421dd4f99ba5a0db121acda70136e66ce27537d66d5258eb84c2`，48 页表、80 fileset 条目。基于 P0-07 打包的 **vendor_boot** 候选 `work/P1/P1-01-Chip48-vendor_boot-39612E4C.img` 已离线校验，SHA256 `92554526a6222097a834f093d0dc14f216280685bbb6bf9a2a05402148c08aca`，未上机且未解决 16 GB。完整记录见 `work/P1/README.md` 和 `docs/HANDOFF.md` 最新补记。以下 v8 栏目只针对另一个尚无产物的后续版本。

## v8 产物登记

状态：**未构建（当前共享工作区无可核验产物）**。这表示尚无可复核的 v8 镜像/清单，不是对其他未共享目录的全盘断言。

| 必填项 | 当前记录 |
|---|---|
| 镜像名与文件路径 | 未提供；未找到 v8 产物 |
| 容器类型及 magic | 未验证 |
| 实际启动链和目标分区 | 未验证；不得把拟采用的 kShimC `boot_a` 当作已打包事实 |
| UniXNU、设备、UEFI、kShimC 源码 HEAD/diff | v8 专属输入未记录 |
| 构建及打包脚本 | v8 专属脚本未记录 |
| 构建输出目录 | 未记录 |
| 镜像大小与 SHA256 | 无产物，无法计算 |
| 构建/离线/真机结果 | 均无 v8 证据 |

已验证回退基线为 P0-07 `vendor_boot`。P1-01 Chip48 是另一个仅离线校验的候选，不能冒充 v8。构建新的 v8 候选前，先固定输入 HEAD/diff、从 P0-07 提取可复用部分，明确选择启动链并记录完整 manifest；设备测试另需当轮授权。

## 备份与设备暂停

原厂 `vendor_boot` 备份：`work/vend40/vendor40.img`；原厂 `boot_a` 和完整 `userdata` 备份尚未发现。`work/vendor-original.img` 为 0 字节。Fastboot 对 `macos` 变量无返回不等于 GPT 已核对。直到备份与分区证据补齐，Codex 不刷写新镜像、不缩放 `userdata`、不创建 `macos` 分区。详情见 `../HANDOFF.md` 最新条目。

DSH 补记（22:02）：用户提供了 Pad6sPro 解锁/降级资料。顶层 `boot.img` 是临时解锁镜像；7z 中的 `images/boot.img` 为 100,663,296 B、SHA256 `65f0c715...c5c12`、CRC32 `0x3ae12408`，匹配小包 `crclist.txt` 的 `boot_ab`，已提取为候选原厂 `boot_a` 来源。该小包不是完整 HyperOS 系统镜像，版本/区域匹配和完整 `userdata` 备份仍未确认。
