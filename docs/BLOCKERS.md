# 当前阻塞与解除条件（2026-12-15）

| 阻塞 | 已知依据 | 解除条件 |
|---|---|
| 16 GB 内存稳定性和高 bank 验收 | 真机已识别 **15.22 GiB**（14 GiB window + 高 4 GiB bank），普通重启后仍为 16,344,924,160 B，10 GiB 分配测试完成 | 继续高 bank 长时间运行、显示/触控/GPU/音频/Wi-Fi/温控回归 |
| 1 TB 未用于 macOS Data | 实机 Data 约 210 GiB；设备标称 1 TB；用户要求分区步骤具备可恢复路径 | 只读核对 LUN0 GPT、userdata 边界和 Data store，产出 512GB `macos`/455GiB Data 方案、GPT/seed/manifest 与回退备份，再取得当轮写入授权 |
| Wi-Fi 慢 | 用户实测主观反馈；没有可靠吞吐与协商速率数字 | 同热点对照测试，并比对新上游代码，明确瓶颈后最小移植 |
| 键盘与输入法 | 用户反馈键位对不上、切换输入法失败 | 复现具体按键、修饰键及输入源状态，区分驱动与系统设置 |
| 温控及长期充电 | 用户确认达到 100%，低功耗后改善；正常负载长期数据不足 | 保持过热保护，记录空闲/持续负载与重启后的温度、功耗、充电电流 |
| 其他历史候选未全部复核 | P1-01 与 PR #183/kShimC 独立链仍未在本轮取得完整真机验收；当前 15.22 GiB 结果属于 candidate14-high | 与当前 15.22 GiB 候选分开记录，不把本轮结果回填到未测试候选 |

## 已恢复的观察项（按用户决定暂不主动复测）

- **15.22 GiB 候选启停间歇性触控失效**：2026-12-15 一次正常重启后的启动中，触控失效，再次重启恢复。用户确认不是 10 GiB/perl 压测引起；两帧 `kern.unixnu_touch_diag` 显示 touch 线程持续处理 type2/type4 帧、`abnormal-run=0`、无 rebuild/heal。用户 02:18 决定：当前已恢复，不再围绕此点反复重启测试；作为疑点保留。若后续复现，先保留失败现场，在未重启状态读取 `kern.unixnu_touch_diag`（按住屏幕）并收集 HID/backboardd 日志，再决定是否回退 `candidate14` 或排查高 4 GiB bank。
- 详细证据：`../work/P1/memory16/device-test-20261215/touch-diag-before-reboot.png`、`touch-diag-after-reboot.png`、`FLASH_LOG.md`。

历史失败材料见 `../HANDOVER.md` 与 `../work/P1/README.md`；其中旧“恢复启动”判断已被 P0-07 用户实机重启结果取代。重新尝试历史方案必须有新代码或新日志依据。
