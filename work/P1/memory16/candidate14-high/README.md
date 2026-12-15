# EZHY-002-MEM14-HIGHBANK-02

- 日期：2026-12-15
- 状态：**已刷入 boot_a 并成功启动 macOS；容量 15.22 GiB 已真机验证，重启/压力/长期稳定性待验收**。
- 目的：修复高 4 GiB 区间未被 UEFI 标为可用内存的问题，只更换 loader，ADT/内核/vendor_boot 不变。

## 真机证据给出的结论

前一轮已写入并启动 `candidate14`。读取结果为：

```text
hw.memsize = 12049956864 B = 11.222397 GiB
kern.boot_payload_memory:
  window 0x880000400+0x380000000 usable 0x27a4fc000
```

- `darwinboot-memory-size` 实际为 `<0000008003000000>` = `0x380000000`（14 GiB）；
- `darwinboot-memory-floor` = `0x880000000`；
- window 起点 `0x880000400`，末端 `0xc00000400`；
- usable 仅 `0x27a4fc000` = 9.911118 GiB，排除 `4.088882 GiB`；
- 旧 9 GiB 基线的 OS 可用内存外可见低 bank 为 1.364319 GiB；当前对应量为 1.311279 GiB。

排除量约 4.089 GiB，与旧 outside 表中的高区间 `0xb00010000+0xffff0000`（3.999939 GiB）高度吻合。检查 `uefi-sheng` 源码后找到直接原因：

```c
UINT64 End = MIN (Free[I].End, 0xb00000000ULL) & ~0xfffULL;
```

这是 12 GiB 机型的 44 GiB 上限；16 GB 机型的 `/memory` bank 到 `0xc00000000`，但最后 4 GiB 被这里截掉，导致 UEFI 内存图不包含该区间，DarwinBoot 随后把它记入 excluded。

## 本轮改动

- 在隔离 worktree `/root/sheng/dsh-worktrees/EZHY-002-uefi-high`（分支 `dsh/EZHY-002-highbank`，HEAD `1f116c58`）把上限改为 `0xc00000000ULL`；补丁见 `highbank-memory-map.patch`。
- 重新构建 UEFI；DarwinBoot 的 `.text` 与上一候选一致，说明该 loader 的窗口上限/解析逻辑没有回退。
- 重新构建只含 UEFI、空 ramdisk 的 boot v4；未改 `vendor_boot`；内核、ADT 仍使用已验证能启动 14 GiB 窗口的版本。

## 产物

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `SILICIUM_UEFI.fd` | 3,145,728 | `a5dd57310b876dc4a362aefd02847e5ca187ec28b34ef816daa6ac486c57caaf` |
| `boot-loader-v4.img` | 1,191,936 | `e7359c68eb10858c184d85cb3bdcdd94dbc2e1a304e13396ef9716ff25fc5c5d` |
| `boot-loader-v0.img` | 1,191,936 | — |
| `highbank-memory-map.patch` | — | `df694d91639c2a99fe68e2bc9432629ce481477a667065a4ae4ca4ced83f88d1` |

## 真机结果

- 2026-12-15 01:44，用户再次进入 Fastboot；只写入 `boot_a = boot-loader-v4.img`，写入/重启均成功。未改 `vendor_boot`、ADT 或内核。
- 重启后进入 macOS 桌面；用户截图（证据目录 `../device-test-20261215/`，`boot-success-about-15.22GB.png`）显示：
  - “关于本机”内存 **15.22 GB**；
  - `sysctl -n hw.memsize` = **16,344,924,160 B** = 15.222397 GiB；
  - `kern.boot_payload_memory` = `window 0x880000400+0x380000000 usable 0x37a4fc000`；
  - 窗口仍为 14 GiB，usable 从 `0x27a4fc000` 变为 `0x37a4fc000`，正好多 4 GiB；
  - 芯片、桌面、菜单栏和 Data 仍可见。
- 结论：高 4 GiB bank 已进入 UEFI conventional map，之前把它排除的问题已定位并修复。容量从基线 10.36 GiB → 11.22 GiB（仅 14 GiB window）→ **15.22 GiB**。
- 尚待验收：显示/触控/GPU/音频/Wi-Fi、温控和长期稳定性。当前不把它标为最终 16 GB 稳定完成。
- 已知观察项：普通重启已验证内存保持，且一次重启后的启动曾出现触控失效，再次重启恢复；用户决定不主动复测，作为疑点记录。touch 诊断显示线程持续读帧、无 abnormal/rebuild；若复现再保留现场并查 HID/上层日志。
- 回退：`../candidate14/boot-loader-v4.img`（SHA256 `aebcd95eee7f6f9e1029aefe36b05582bfde5014df9055ec28eb2cb0e31598c3`）可回到 11.22 GiB 的可启动状态；`../candidate14/vendor_boot-14G-39612E4C.img` 可恢复对应 vendor_boot。
