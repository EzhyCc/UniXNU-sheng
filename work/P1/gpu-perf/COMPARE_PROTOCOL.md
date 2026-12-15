# EZHY-005：P1 vs hybrid 可重复对比协议

- 前置：hybrid 必须能进入 macOS 桌面。2026-12-15 23:55 首启停在 UniXNU 菜单已失败并回退；**先解决启动，再做本协议**。
- 约束：不覆盖当前可启动镜像、不动旧 root、不动 Android userdata、不动 `vendor_boot_a`。刷写仅在用户进入 Fastboot 并当轮授权后执行（见 `docs/PR183_HANDOFF.md` §8）。

---

## 1. 对比矩阵（一次只动一个变量）

| 轮次 | 镜像 | 额外参数 | 测什么 | 检验假设 |
|---|---|---|---|---|
| B0 | P1 fastmenu（回退后现状） | 无 | 基线 | — |
| B1 | hybrid | 全默认（dcvs=1, llcc=1, ifpc=0） | 与 B0 同场景 | LLCC + PR DCVS 策略整体 |
| B2 | hybrid | `gpu-dcvs=0` | 同上 | H1 DCVS 压频 |
| B3 | hybrid | `gpu-dcvs-min=5 gpu-dcvs-active-min=6` | 同上 | H1 收紧 floor |
| B4 | hybrid | `gpu-llcc=0` | 同上 | H2 LLCC |
| B5 | hybrid | `gpu-ifpc=1` | 帧时间/功耗（可选） | IFPC 收益/风险，非卡顿首选 |
| B6 | hybrid | `gpu-owned-coherent=1`（若 B1 为 0） | Metal 设备完整性 | H3 |

B2–B6 若无法运行期改 boot-args，需由 DSH 在 VM 重打包（改 `unixnu.toml` entry `xnu.args` 或 board `kernel_args` 后走 `package_pr183_hybrid.py` 链）；每次重打包记录新镜像 SHA256，**独立命名**（如 `boot_a-…-pr183-hybrid-dcvs0.img`），不覆盖 `ff929286…` 原 hybrid。

## 2. 每轮固定场景与记录（与 DEVICE_MEASURE_PLAN 一致）

每个场景在同一台设备、同一亮度（手动固定）、同一网络下：

1. **空闲桌面** 30 s → 采 C/D
2. **系统设置**：打开 → 逐页滚动 Wi-Fi/通用/显示 各 10 s → 采 C/D/E + 主观分（1 流畅 – 5 卡死）
3. **Safari** 长页滚动 10 s → 采 C/D
4. **CPU 负载**（`yes > /dev/null` ×4）下重复 2 → 看是否热限叠加

记录字段：

```
轮次/镜像SHA/参数全串/kern.bootargs全文/
WindowServer%CPU / GPU freq / GPU active% /
设置页主观分 / 备注（掉帧点、黑屏、回菜单）
```

## 3. 验收与判定

- **编译通过 ≠ 离线校验 ≠ 真机验证 ≠ 长期稳定**。本协议只产出「真机单次对比」，长期日用另验收。
- hybrid 通过标准（PR183_HANDOFF §8）：进 macOS、内存约 15 GB、Data 488.55 GB、ioreg 有 AGX/Metal、WindowServer 正常、触控/声音/重启正常。
- 卡顿改善判定：B1 设置页主观分 ≤ B0-1 且 GPU active% 上升/频率不塌 → 有效；仅某轮生效则定位到该参数。
- **任何一轮出现 Metal 丢失/`WSSystemCanCompositeWithMetal`：立即停，查 `gpu-bundle-system` 与 `gpu-owned-coherent`，不要继续调频。**

## 4. 回退

每轮结束若不稳定，刷回 `boot_a-kShimC-android-macos-fastmenu.img`（SHA `7e68cac62f4488e0b5a7f7dcaec7360d0f16579af4b403bbf4b6181d3cb80a59`）。旧 root / userdata 全程不动。

## 5. 文件归属

- 本目录 `work/P1/gpu-perf/`：WorkBuddy（EZHY-005）分析、协议、上游存档
- 刷写日志/镜像：`C:\SGL\kshimc-build\`（DSH 主责）
- 真机截图/录像：`work/P1/1tb/`（DSH）或 `work/P1/gpu-perf/device-*/`
- 共享 `TASKS.md`/`HANDOFF.md`：只追加，不覆盖他人条目
