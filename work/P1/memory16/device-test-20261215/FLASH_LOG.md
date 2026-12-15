# 14 GiB 候选首次真机写入记录

- 时间：2026-12-15 01:18 +08:00 前后
- 设备：sheng，序列号 `d48878fe`，Fastboot 模式
- 授权：用户先明确“准备好了就直接真机检验”，并确认设备已连接；按上一轮列出的成对写入、重启、异常回退步骤执行。
- 写入前：`product=sheng`、`current-slot=a`、`slot-successful:a=yes`、`unlocked=yes`；
  `boot_a` 192 MiB、`vendor_boot`/`vendor_boot_a` 各 96 MiB。
- 尝试 `fastboot fetch` 读取原 `boot_a`/`vendor_boot`/`vendor_boot_a`：设备不支持 fetch，未取得原分区镜像；用户此前已明确取消备份/还原前置。
- 写入（均在 `flash-transcript.txt` 有完整回显，三条均 exit 0、`Finished`）：
  1. `fastboot flash boot_a boot-loader-v4.img`，1,164 KiB，SHA256 `AEBCD95EEE7F6F9E1029AEFE36B05582BFDE5014DF9055EC28EB2CB0E31598C3`；
  2. `fastboot flash vendor_boot vendor_boot-14G-39612E4C.img`，98,304 KiB，SHA256 `41714C0AF51700CCE5390FE1766DCC3A206258591924264A485FAFF4F5EFA567`；
  3. `fastboot flash vendor_boot_a vendor_boot-14G-39612E4C.img`，同 SHA256；
  4. `fastboot reboot`，exit 0。
- 写入后约 45 秒：Windows 侧 `fastboot devices` 与 `adb devices` 均无设备。随后用户发来的照片显示平板已进入 macOS 桌面，终端已打开、Dock/壁纸/菜单栏存在；“关于本机”显示 **11.22 GB 内存**、芯片 **Qualcomm Snapdragon 8 Gen 2**。这说明候选可以启动且芯片显示正常，但内存尚未达到 14 GiB 目标。
- 证据照片：`boot-success-about.jpg`，147,403 B，SHA256 `bc5b012e47e74345a239ba6acc97b826809702a7aa1efead6ef5fb89f7cd3c53`（用户提供；画面还显示 macOS Golden Gate 27.3、MacBook Pro 名称、2048×2032 显示等既有伪装信息）。
- 已知对比：上一稳定读数为 `hw.memsize=11,128,602,624` B（10.364 GiB）。用户随后在平板终端实际读取：`hw.memsize=12,049,956,864` B = **11.222397 GiB**。相对基线增加 921,354,240 B（0.858078 GiB）。
- `kern.boot_payload_memory` 实际值（截图 `sysctl-window.png`）：`window 0x880000400+0x380000000 usable 0x27a4fc000`。即请求的 14 GiB window 已被接受，起点符合 floor（0x880000400），window 末端为 `0xc00000400`；但 usable 只有 `0x27a4fc000` = **9.911118 GiB**，被排除 **4.088882 GiB**。
- 同次读取：`vm.pagesize=4096`、`vm.pages=2859000`（2,859,000 页，仅作辅助，不等同于 hw.memsize/4096）。`hw.memsize - usable` = 1.311279 GiB，来自 window 外的可见内存；旧基线该值为 1.364319 GiB，候选中减少约 0.053 GiB，需后续核对。
- 结论：**窗口大小/loader 上限这一层已生效（14 GiB）；主要缺口是窗口内部的排除区。** 被排除的 4.088882 GiB 与旧 outside 表中的高区间 `0xb00010000+0xffff0000`（3.999939 GiB）高度接近，另有约 0.089 GiB 额外排除。下一步必须读取实际 `darwinboot-memory-excluded` 表来确认，不可仅按假设改代码。
- 尚待记录：`ioreg` 的 `darwinboot-memory-size/floor/excluded/outside-kept`、`ioreg` memory 节点、菜单标题、Data/正常重启、显示/触控/GPU/Wi-Fi 和稳定性。当前是“能进入桌面、窗口 14 GiB、可用内存部分提升”，尚未完成 16 GB 验收。

## 01:40 根因定位

用户随后给出 `ioreg -p IODeviceTree -n chosen -r -l -w0 | grep 'darwinboot-memory'` 截图（`ioreg-memory.png`，SHA256 `dda066833219125751f9e25f3b7a4972ccda35037211b682d789fc7a10df6d5f`）。关键属性：
- `darwinboot-memory-size = <0000008003000000>` = `0x380000000` (14 GiB)；
- `darwinboot-memory-floor = <0000008008000000>` = `0x880000000`；
- `darwinboot-memory-excluded` 已被 loader 写入非零值；
- window floor、size 与 boot_args 一致，说明问题不在 ADT 或 WindowSize 上限。

检查 `uefi-sheng/Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c` 发现第 423 行（现工作树）：
```c
UINT64 End = MIN (Free[I].End, 0xb00000000ULL) & ~0xfffULL;
```
该上限是 12 GiB 机型顶部，将 16 GB `/memory` bank 的 `0xb00000000..0xc00000000` 最后 4 GiB 从动态空闲区补入 UEFI 内存图时截掉。旧 9 GiB loader 的 outside 表曾把这 4 GiB 视为 conventional；当前重建 UEFI 把它从 conventional map 去掉，DarwinBoot 于是记录为 excluded，与实测排除量 4.088882 GiB 吻合。

已在隔离 UEFI worktree `dsh/EZHY-002-highbank` 将上限改为 `0xc00000000ULL` 并构建新 loader：
- 新 FD SHA256 `a5dd57310b876dc4a362aefd02847e5ca187ec28b34ef816daa6ac486c57caaf`；
- 新 boot v4 SHA256 `e7359c68eb10858c184d85cb3bdcdd94dbc2e1a304e13396ef9716ff25fc5c5d`；
- DarwinBoot `.text` 与上一候选一致；vendor_boot/ADT/48 页内核保持不变。
- **尚未刷入**；下一步只需再次进入 Fastboot 并写 boot_a，随后观察内存和稳定性。

## 01:44 第二候选（高 4 GiB 修复）已刷入 boot_a

- 用户再次连接并确认 Fastboot；`current-slot` 仍为 `a`。本轮只执行 `fastboot flash boot_a candidate14-high/boot-loader-v4.img`，回显 `Sending/ Writing OKAY / Finished`，随后 `fastboot reboot` 成功。记录：`flash-high-transcript.txt`。
- 写入镜像 SHA256 `e7359c68eb10858c184d85cb3bdcdd94dbc2e1a304e13396ef9716ff25fc5c5d`。没有修改 `vendor_boot`、ADT、内核或 Data。
- 重启后约 35 秒设备不在 Fastboot；再过约 25 秒对 `<TABLET_LAN_IP>` 的 ping 恢复为 True，22 端口仍关闭。**可确定设备已离开 Fastboot 且网络启动，但尚未读取桌面/内存值；等待用户反馈。**
- 若高 4 GiB 修复生效，预期 `kern.boot_payload_memory` 的 usable 从 `0x27a4fc000` 提升，`hw.memsize` 从 12,049,956,864 B 提升。若仍只显示 11.22 GiB，需继续检查 UEFI map/高 bank 的排除原因；若出现 DxeCore abort、黑屏或自动返回 Fastboot，回写 `../candidate14/boot-loader-v4.img`（SHA256 `aebcd95e...598c3`）。

## 01:48 高 4 GiB 修复真机生效

用户提供的 macOS“关于本机”和终端截图（`boot-success-about-15.22GB.png`，SHA256 `5012a7bd78279684ca224a0b449cf6d9836faad220a107280045329dbc060ee0`）显示：

- “关于本机”内存 **15.22 GB**；
- `sysctl -n hw.memsize` = **16,344,924,160 B** = 15.222397 GiB（比 11.222397 GiB 精确增加 4 GiB）；
- `kern.boot_payload_memory` = `window 0x880000400+0x380000000 usable 0x37a4fc000`；
- usable 从 `0x27a4fc000` 增到 `0x37a4fc000`，即多出 **4 GiB**；窗口大小仍为 14 GiB；
- 芯片仍显示 Qualcomm Snapdragon 8 Gen 2，桌面、菜单栏、显示器与 Data 仍可用。

结论：`MemoryMapLib.c` 把动态补全的 16 GB bank 上界从 `0xb00000000` 接到 `0xc00000000` 后，原本被排除的高 4 GiB 已进入 UEFI 可用内存图；当前可见内存从 10.36 GiB（基线）→ 11.22 GiB（仅 14 GiB window）→ **15.22 GiB**。这解决了容量识别，但正常重启、长时间稳定性和高负载仍未验收。

下一步：等待正常重启与高内存压力测试；另外保留 `candidate14-high/boot-loader-v4.img` 作为当前成功状态。

## 01:55 10 GiB 压力测试完成，但用户报告触控失效

- 用户截图（`stress-10GiB-memory15.22.png`，SHA256 `f3f5ca66a7a4ed68eb41709c2079788574c934304592ecc825cd464482a7815e`）显示：终端执行 10 GiB Perl 分配后输出 `10 GiB allocated`，等待 60 秒后输出 `done` 并回到 `unixnu@192 ~ %`；同一画面“关于本机”仍显示 15.22 GB 内存，Data 仍可见。10 GiB 高内存分配这一轮未导致可见重启/黑屏。
- **新问题：用户报告此版本屏幕触控失效。** 该问题尚未定位；需要先确认：
  1. 触控在 10 GiB 压力测试之前是否可用，还是测试之后才失效？
  2. 最近一次正常重启后，触控是否从一开始就完全无响应？
  3. 在平板终端运行下面的只读命令，并把输出或截图发来：
     ```bash
     sysctl -n kern.unixnu_touch_diag
     ```
     该命令返回触控线程的一帧状态（`native_touch_snapshot`）；若内核返回 `unknown oid` 或没有数据，也能据此判断是驱动未注册还是线程/硬件失败。
- 暂时不要把当前高内存候选标为“稳定完成”；先解决触控回归，再继续正常重启/外设/长期稳定性验收。

- 若失败：可用 `work/sheng-27.3-P0-02-Normal.img` 恢复 boot_a、`work/P0-07-Auto3s-vendor_boot-BB001468.img` 恢复 vendor_boot（需回到 Fastboot 后另行执行）。

原始文件：`pre-flash-state.txt`、`flash-transcript.txt`、`flash14.ps1`。

## 02:06 重启后触控恢复；触控线程在故障时仍运行

- 用户给出重启前诊断图 `touch-diag-before-reboot.png`（SHA256 `ebbe8f39...fd55d09`）和重启后图 `touch-diag-after-reboot.png`（SHA256 `33f59a27...c9a5311`），并确认“重启后已恢复屏幕触控”。
- 重启前诊断：`frames=10524 type=2 contacts=0 reference=1 quiet=8 reference-frames=9264 type2=373 type4=10149`，`abnormal-run=0`、`rebuilds lid=0 heal=0`、`touch doze requests=9 refused=0 wakes=262 announced=2`；`touch ends none=2 far=6 weak=34`，无 overflow。
- 重启后诊断：`frames=12561 type=2 contacts=0 reference=1 quiet=8 reference-frames=12042 type2=66 type4=12493`，`abnormal-run=0`、`rebuilds 0`、`doze requests=2 refused=0 wakes=64 announced=2`；`touch ends none=0 far=2 weak=2`，无 overflow。
- 两张诊断都在没有手指接触时取得，`contacts=0` 本身不等于故障；关键是触控内核线程在重启前仍持续处理 type2/type4 帧，未见 abnormal/rebuild/heal。因此硬件读取链路没有完全停止，故障点可能在 HID 投递/上层输入服务，或控制器在压力下的状态需要重启重新初始化。
- 已确认完整重启可恢复触控。需要复现来确定是否由 10 GiB 压力触发，以及是否与高 4 GiB bank 有关；当前不按“永久损坏”处理，也仍未完成稳定性验收。
- **用户 02:12 澄清**：触控失效不是由这里的 10 GiB/perl 操作触发；失效发生在那次正常重启后的启动中，随后再次重启才恢复。因此当前证据更符合**启停间歇性触控/HID 初始化问题**。
- **02:15 重启后内存确认**：用户截图 `memsize-after-touch-recovery.png`（SHA256 `6c9b43b3...794e43`）显示 `sysctl -n hw.memsize` = `16344924160`。普通重启后 15.22 GiB 保持，触控也已恢复。触控问题尚未定位；下一步需要在多次正常重启中记录触控成/败，并在失败时先抓 HID/上层日志再重启。

## 02:18 用户决定：记录疑点，不再主动复测

- 用户表示触控已恢复，不应围绕该点反复重启/测试；后续若复现再调查。此决定已写入共享记录。
- 当前结论保持不变：15.22 GiB、普通重启保持、10 GiB 分配已通过；触控失效作为“一次重启后的启动未恢复，再次重启恢复”的观察项保留，不列为当前阻塞。
- 不再安排主动重启复测；后续如有复现，优先保留现场、读取 `kern.unixnu_touch_diag` 和 HID/上层日志再处理。
