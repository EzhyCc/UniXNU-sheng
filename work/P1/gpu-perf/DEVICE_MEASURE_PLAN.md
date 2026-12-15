# EZHY-005：P1 基线只读测量清单（CPU / GPU / WindowServer）

- 适用：设备当前运行 P1 `boot_a-kShimC-android-macos-fastmenu.img`（hybrid 已于 12-16 00:02 回退）
- 性质：**全部只读**。不刷机、不改设置、不删数据。需要 sudo 的条目会标注，可跳过。
- 执行：本会话 SSH 被安全策略拦截，请用户在平板 macOS 终端（或 `C:\SGL\mac_ssh.py` 可用的环境）执行。
- 采集时机建议：① 空闲桌面 ② 打开「系统设置」并滚动 ③ Safari 滚动长页 ④ 终端跑 `yes > /dev/null` 负载时 —— 四个场景各存一份。

---

## A. 环境与启动参数（必做，30 秒）

```bash
sw_vers
uptime
sysctl -n kern.bootargs
sysctl -n hw.memsize
system_profiler SPDisplaysDataType 2>/dev/null | head -40
```

**看什么**：
- `kern.bootargs` 全文存档。确认有没有 `gpu-dcvs=1`、`gpu-ifpc`、`gpu-llcc`、`gpu-owned-coherent`、`gpu-bundle-system`。
- **若出现 `gpu-bundle-system=1`：立即停止性能测量并回报**（会杀 Metal，见 FAILED_ATTEMPTS.md）。
- `gpu-owned-coherent` 若缺失或 =0，记入 H3 假设证据。

## B. GPU / Metal 栈（必做）

```bash
ioreg -l -w0 | grep -iE "AGXAccelerator|MetalPluginName|NativeAdreno|AGXDeviceUserClient|OwnedCoherent|GPUBundle" | head -40
ioreg -r -c AGXAccelerator -w0 | head -60
ps aux | grep -iE "WindowServer|Metal" | grep -v grep
```

**看什么**：`MetalPluginName=NativeAdrenoMetal`、WindowServer 带 `AGXDeviceUserClient`、`NativeAdrenoParamsOwnedCoherent` 是否存在（H3）。

## C. WindowServer / 进程负载（每个场景）

```bash
# 场景快照：先复现场景（如滚动系统设置），再立刻执行
top -l 2 -n 12 -stats pid,command,cpu,mem,threads | tail -25
ps -A -o pid,%cpu,%mem,comm | sort -k2 -rn | head -15
```

**看什么**：`WindowServer` 的 %CPU。滚动系统设置时若 WindowServer 长期 >100%（多核）或主线程卡住，记入 H1/H5。

## D. CPU 频率 / 功耗（需 sudo，可选但推荐）

```bash
sudo powermetrics --samplers cpu_power,gpu_power -n 1 -i 2000 2>/dev/null | grep -iE "CPU Power|GPU Power|frequency|Active residency|GPU HW active|idle" | head -30
```

**看什么**（对应 H1/H4）：
- 滚动系统设置时 **GPU HW active residency / GPU frequency** 是否停在低档（220/348 MHz）。
- CPU 频率是否被压（热限）。

## E. 日志（卡顿现场抓一次）

```bash
log show --last 3m --predicate 'process == "WindowServer"' 2>/dev/null | tail -40
log show --last 3m --predicate 'eventMessage CONTAINS[c] "Metal" OR eventMessage CONTAINS[c] "AGX" OR eventMessage CONTAINS[c] "composit"' 2>/dev/null | tail -40
```

**看什么**：`WSSystemCanCompositeWithMetal`、Metal 设备超时、GPU reset、IFPC/LLCC 相关报错。

## F. 遥测（仅 hybrid 有意义；P1 上可留作对照）

PR 版内核通过 BootLog 输出 `native_gpu_ifpc` / `native_gpu_llcc` / `native_gpu_dcvs` 计数。P1 内核若无这些符号则无输出，属正常：

```bash
dmesg 2>/dev/null | grep -iE "gpu|ifpc|llcc|dcvs" | tail -30
log show --last 10m --predicate 'sender CONTAINS "kernel"' 2>/dev/null | grep -iE "gpu|ifpc|llcc|dcvs" | tail -30
```

---

## 回传格式（便于并入 REPORT）

```
场景: 空闲 / 系统设置滚动 / Safari / 负载
kern.bootargs: <全文>
WindowServer %CPU: <n>
GPU (powermetrics): <freq / active% 或 无 sudo>
关键 ioreg 行: <…>
主观: 设置页卡/不卡，1-5 分
```

主回报文件建议放 `work/P1/gpu-perf/device-baseline-<时间>.txt`（由用户或 DSH 落盘）。
