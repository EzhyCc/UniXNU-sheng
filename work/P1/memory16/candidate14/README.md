# EZHY-002-MEM14-OFFLINE-01

- 日期：2026-12-14
- 设备：小米 Pad 6S Pro（sheng，SM8550，标称 16 GB）
- 状态：**2026-12-15 真机写入并启动到 macOS，但内存仅 11.22 GiB；已被 `candidate14-high` 的 15.22 GiB 结果取代，保留作回退。** 原始离线构建/静态校验说明仍见下文。
- 自主项目编号：未指定；本文件中的 `EZHY-002` 是共享任务编号，不是项目代号
- 完整清单：[manifest.json](./manifest.json)

## 这轮做了什么

以我们当前的 managed-window 内核路线为主，把 `owned_memory_size` 从 9 GiB 提到 14 GiB，同时借用 mi6spro 的 16 GiB 容量前提：

| 项目 | 本候选 |
|---|---|
| window 大小 | `0x380000000` = 14 GiB |
| window floor | `0x880000000` |
| window 末端（不含） | `0xc00000000` |
| loader 上限 | `0x400000000` = 16 GiB |
| ADT 生成器上限 | 16 GiB |
| bootstrap tables | 48 × 4 KiB 页 |
| low-bank outside adoption | 保留 |
| `outside-kept` | `0xd0000000+0x10000`、`0x800000000+0x300000000` |

已知空闲窗口内 13.911072 GiB，加上低 bank outside 1.364319 GiB，合计 15.275391 GiB。该数字是已知区间上限，不是已经实测的 `hw.memsize`。

## 产物

| 文件 | 字节 | SHA256 | 用途 |
|---|---:|---|---|
| `SILICIUM_UEFI.fd` | 3,145,728 | `3eee01f2be594d62fbb978c58c897b1a2f62d2e954c5c466f3fb0b8942264117` | 重建的 UEFI；DarwinBoot 上限已改为 16 GiB |
| `boot-loader-v4.img` | 1,191,936 | `aebcd95eee7f6f9e1029aefe36b05582bfde5014df9055ec28eb2cb0e31598c3` | boot header v4，空 ramdisk，内嵌上表 UEFI |
| `vendor_boot-14G-39612E4C.img` | 100,663,296 | `41714c0af51700cce5390fe1766dcc3a206258591924264a485faff4f5efa567` | 14 GiB ADT + P1 48 页内核 + P0-07 payload 骨架 |
| `kernel.macho` | 143,966,208 | `d2de0593f37be7922ebeed0e1db388e9d00612213ed4d1ee2b4fa4f4f0f1a8b6` | P1 内核（已绑定 P0-07 seed） |
| `kernel.macho.adt` | 18,628 | `0491089dcd0e0ff7dd485340c702e234b350b798301d7e095754579aa88d67c8` | 本轮 14 GiB ADT |
| `source-changes.patch` | — | `1a2008f3a4fc2864d9e7af80be68a724eac09e8e50f4871438ff003cbbc95d91` | 隔离工作树中的源码改动 |
| `board-memory14.patch` | — | `770ad933c514b88406effcad233ba191c034f6af023c913309a4437e0e40cd26` | 供后续从 board.toml 重新生成 ADT 时使用；未应用到 device-hm |

`boot-loader-v4.img` 与 `vendor_boot-14G-39612E4C.img` 是一对：前者只带 UEFI，不带 payload ramdisk；后者带实际 payload。不要只写 loader 却保留旧 vendor_boot，也不要只写 vendor_boot 而使用仍拒绝 14 GiB 的 loader。

## 校验结果

- `WindowSize.h` host 测试通过：接受 14/15/16 GiB，拒绝 16 GiB 以上的未对齐值。
- 生成器：接受 `0x380000000`、`0x400000000`；拒绝 `0x400200000`、`0x400000002`。
- UEFI 编译通过（CLANGPDB DEBUG AARCH64）；DarwinBoot PE 反汇编确认上界 9 GiB → 16 GiB。见 `loader-bound-disassembly.txt` 和 `firmware-verification.json`。
- vendor_boot 解包/重打包、ramdisk 编解码与 FAT 回读通过。
- `unixnu.toml`：标题 `14G Window K-39612E4C`、`timeout=3`、无 `data-reset`；内核参数与 P0-07 保持一致。
- 内核：48 个 bootstrap 页；80 个 fileset 条目；`kernel_sha256` 与 HMAC sidecar 匹配。
- boot 镜像：v4，ramdisk 为 0；内嵌 FD 与 `SILICIUM_UEFI.fd` 相同；内嵌 DarwinBoot PE 与提取的候选 PE 相同。
- 保留 P0-07 的 `scratch-data.img`、`kernel.macho.vroot`、`kernel.macho.gpuaddon`、`kernel.macho.trustcache`。Data UUID 仍为 `AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0`。

## 尚未验证

以下都只能由设备启动和压力测试回答：

1. 16 GB 实机的真实 RAM map 是否给 14 GiB 窗口留下足够连续的可用区间；
2. loader 是否实际分配 `0x880000000..0xc00000000` 并只排除预期区间；
3. 先前的 bank1 冻结/闪烁问题是否因把 bank1 纳入主窗口而复发；
4. 48 页 bootstrap 在真实 14 GiB 映射、内核空指针与并发压力下的稳定性；
5. 显示、触控、GPU/Metal、音频、Wi-Fi、正常重启和 Data 保持。

## 使用边界

本目录是离线构建物。没有当轮明确授权时，不对设备执行 `fastboot boot`、`fastboot flash`、分区调整或 `erase`。设备当前镜像与 `boot_a` 现有内容的逐字节关系尚未核对；如需真机测试，先固定当前启动链、候选哈希和回退目标，再单独记录授权与结果。

## 复查入口

在 WSL 中可重新执行：

```bash
python3 /root/sheng/shared/work/P1/memory16/verify14.py
python3 /root/sheng/shared/work/P1/memory16/verify_firmware.py
python3 /root/sheng/shared/work/P1/memory16/verify_kernel.py
bash /root/sheng/shared/work/P1/memory16/final_audit.sh
```

`final_audit.sh` 还会反向检查 `source-changes.patch` 已完整落在隔离工作树、检查 `board-memory14.patch` 可干净应用到当前 `device-hm`（但不应用），并复核 host 测试和生成器边界。

