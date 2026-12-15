# 上游项目与近期分支核对（2026-12-16）

核对对象：`UniXNU/UniXNU-sheng`、`UniXNU/UniXNU` 的 main、PR 列表、分支 head；本地 P1 core `77b6ba9` 和 P1 AdrenoMetal `aa461d2`。

## 结论摘要

- **P1 当前 core `77b6ba9` 没有合入官方 core main 的两个关键性能修复：#346（compositor worker scheduling / fence watcher QoS）和 #366（strip DEVELOPMENT/UBSan debug）**。这是之前分析漏掉的，和“打开 Safari/系统设置就卡”比单纯的 CA 递归更值得先补。
- **P1 当前也没有 PR #183 的 GPU IFPC/LLCC/DCVS、显示待机等代码**；已构建的 hybrid 是 P1 旧 core + PR 部分文件 + stub，因此既不是性能基线也不是全量 PR。
- **官方没有任何直接修复 `CA::OGL::render_layers` 递归的 commit**；xfltd 页面触发 Apple SkyLight/QuartzCore 递归的说法仍成立，不能被 #346/#366 自动解决。
- `fix/gpu-scheduling-and-metal` 是 **2026-11-02 已合并的 PR #58**，不是新分支；其前端分支在 11-03 后未再更新。
- `perf/macos-gpu-pacing`、`fix/metal-pin-main-integration`、`perf/turnip-tile-scissor-and-gpu-pacing` 都是 **11 月旧分支/未合并实验**，不是针对 CA 递归的修复。

## 上游 PR / 分支逐项

| 上游项 | 状态/日期 | 实际内容 | 对当前问题的意义 |
|---|---|---|---|
| UniXNU PR #58 / 分支 `fix/gpu-scheduling-and-metal` | 2026-11-02 merged | `fix(sheng): integrate Wi-Fi state, GPU scheduling and latency capture`；后续提交主要是 latency 诊断/捕获 | 已在 main；**不是**待合的新修复，前端分支 head 11-03 已落后 |
| UniXNU-sheng 分支 `perf/macos-gpu-pacing` | 11-18，未在 main | `chore(macos): point macOS lab core ref to GPU pacing branch` | 只是 core ref，未证明可发布；不能当修复 |
| UniXNU 分支 `perf/turnip-tile-scissor-and-gpu-pacing` | 11-18，未在 main | skip invisible GMEM tiles、clip scissored passes、scope host imports | Turnip tiles 性能优化；不是 CA 递归修复 |
| UniXNU 分支 `fix/metal-pin-main-integration` | 11-16，未在 main | 合并当前 core 并选择合格的 Metal main revision | 集成/选版，不是新用户态修复 |
| UniXNU core PR #346 / `9051705` + `0e5f683`，merge `204b543` | 2026-12-01 merged | compositor worker scheduling；render server 设置 user-interactive QoS，CoreAnimation Mach scheduling policy 传给四个 runtime workers；fence watcher 继承请求线程 QoS；更新 AdrenoMetal pin 和 fence QoS 补丁 | **直接涉及 WindowServer/compositor 调度；P1 没有；应优先补** |
| UniXNU core PR #366 / `4e9ef64`，merge `46e7331` | 2026-12-11/12 merged | 去掉 DEVELOPMENT 的 IOTRACKING/IOKITSTATS/LOCK_STATS/CONFIG_IOTRACE，UBSan minimal runtime；>8GiB压缩机与 locationd 修复 | **P1 没有；会减少内核 debug 开销；应补并重建驱动 archives** |
| UniXNU-sheng PR #183 / `48e6ba4` | open，based 639d6a0 | display standby、panel bias cold-init、HW VBlank IRQ、PSCI sleep、Wi-Fi ASPM/M3、GPU/power tuning | 官方主线基线已带 #346/#366；P1 hybrid 没有；当前 hybrid 启动失败，仍不是全量 |
| Core PR #352 / `f6f0a68` | 2026-12-12 merged | wallpaper-first lightweight-first ordered session restorer | 会话恢复/启动路径，不是 CA 递归；P1 没有 |
| Core PR #355 / `c78a0a3` | 2026-12-12 merged | native multitouch trackpad 预链接 | 输入设备；不是浏览器 |
| Core PR #37 / `74afade` | 2026-12-07 merged | Adreno740 coherent import、unlocked retire、WC probe | 已在 core main；P1 使用自定义 AdrenoMetal `aa461d2`（11-28），不等于该 pin |
| UniXNU-sheng PR #182 | open | CoreAudio 低延迟 | 音频，不是 CA |
| UniXNU-sheng PR #191 | open | QcomIris 硬件视频编码 | 视频，不是 CA |
| UniXNU-sheng PR #190/#189/#188/#187/#192/#193 | open | USB/BT/audio/input/charging | 外设与电源，不是 CA |
| Core PR #376/#371 | open | 多 bank memory / 34-page bootstrap | 内存布局；P1 已有 48 页和自定义内存，不是 CA |

## P1 实测缺失证据

- P1 core `77b6ba9` 工作树中没有 `patches/mesa/turnip-darwin-fence-watcher-qos.patch`；
- 没有 `nmb_device_open_with_worker_start`/worker scheduling 集成；
- 没有 `profiles/os/macos-27.3-26C5035r/patches/xnu-12377/macos-perf-strip-dev-overhead.patch`；
- P1 AdrenoMetal 为本地 `aa461d2`（2026-11-28），官方 #346 pin 是 `7296603`（2026-12-01）；`aa461d2` 在官方 AdrenoMetal 仓库中不可见，说明 P1 有自定义性能分支，不能直接用官方 pin 覆盖。

## 接下来应该做

1. **先做 P1 + core #366 内核候选**（EZHY-001 的隔离补丁已准备；需要重建内核和 driver archives；保留当前内核产物）。
2. **再做 P1 + core #346 的 compositor worker/fence QoS 移植**：需要把官方 AdrenoMetal 的 worker callback 逻辑移植到 P1 `aa461d2` 自定义分支，不能直接替换覆盖。
3. 在 P1 基座保留 16GB/14G/455G/旧 root 和 BootReset 的前提下，单独构建、单独验证；暂不把 PR #183 hybrid 当基线。
4. 对 Safari xfltd 的页面级冻结，继续按 EZHY-006 的 B2 单变量测试；#346/#366 不能被宣称为 CA 递归修复。
