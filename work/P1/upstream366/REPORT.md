# EZHY-001：PR #366 strip-debug 增量评估

- 负责人：DSH
- 日期：2026-12-14
- 状态：离线评估与隔离补丁已完成，等待复核；未做完整内核构建、未改镜像、未上机。
- 本地基线：UniXNU `77b6ba9f91412f4956ebbbb089c567cbd88dbff8`（`huanmeng/main` 线）
- 上游依据：UniXNU 官方 `main` `46e733132a52b16fb92f12802cfbe244814e6f2b`，PR #366 中的 `4e9ef64` / `macos-perf-strip-dev-overhead.patch`
- 隔离工作树：`/root/sheng/dsh-worktrees/EZHY-001-strip-debug`
- 隔离分支：`dsh/EZHY-001-strip-debug`（改动未提交）

## 结论

本地 `77b6ba9` 分支可以应用 PR #366 的 strip-debug 增量。该增量是：

1. 新增 `profiles/os/macos-27.3-26C5035r/patches/xnu-12377/macos-perf-strip-dev-overhead.patch`；
2. 在 `profiles/os/macos-27.3-26C5035r/patches/xnu/series` 中，在 `macos-disable-ios-cs-enforcement.patch` 之后、`macos-target-kernel.patch` 之前加入该补丁；
3. 在 `profiles/os/macos-27.3-26C5035r/configs/macos.config` 增加 `CONFIG_XNU_UBSAN_MINIMAL_RUNTIME="DEBUG"`；
4. 在 `scripts/build-xnu-4k-baseline.sh` 的 make 调用中，条件传入 `UBSAN_MINIMAL_RUNTIME`。

这三个本地文件改动保存在 [unixnu-port.patch](./unixnu-port.patch)，新增的 XNU 补丁单独保存在 [macos-perf-strip-dev-overhead.patch](./macos-perf-strip-dev-overhead.patch)。

## 验证

在一次性复制的本地 XNU 源码 `ac9718fb1af618d5ce8678d0dc6e8a58f252216f` 上，按 arch → soc → os → device 的顺序验证完整本地补丁系列：

| 验证 | 结果 |
|---|---|
| 基线（跳过新 strip-debug 补丁） | 182/182 已应用，失败 0 |
| 候选（包含新 strip-debug 补丁） | 183/183 已应用，失败 0 |
| 配置断言 | `IOKIT_DEV`、`LIBKERN_DEV`、`PERF_DBG_DEV`、`MACH_DEV`、`VM_DEV` 均已按上游补丁变换 |
| `zalloc.c` 断言 | 存在 `#if IOTRACKING` 保护 |
| 新补丁内容 | 68 行；SHA256 `23bb88b21a5e72338eba4ac325cce1d02af3c2ff372d80ebd37af73679e66942`，与官方文件一致 |
| `bash -n scripts/build-xnu-4k-baseline.sh` | PASS |
| `git diff --check` | PASS |

详细日志：[基线日志](./xnu-series-baseline.log)、[候选日志](./xnu-series-candidate.log)。

复现脚本：

```bash
python3 work/P1/upstream366/check_xnu_series.py \
  /root/sheng/dsh-worktrees/EZHY-001-strip-debug baseline
python3 work/P1/upstream366/check_xnu_series.py \
  /root/sheng/dsh-worktrees/EZHY-001-strip-debug candidate
```

脚本将 XNU 源码复制到 `/tmp` 的临时目录后应用补丁，不修改项目镜像或设备。

## 构建边界

- **本轮没有做完整内核编译，也没有重建驱动 archives。** 这是增量兼容性评估，不等于 `BUILD_PASS` 或设备验证。
- 上游提交说明明确指出：驱动 archives 共享这些编译标志和 sanitizer 选项，必须从新的编译记录重建，不能只替换 `kernel.macho`。因此后续若采用本补丁，必须将内核和驱动 archives 作为同一候选一起构建。
- 本地 `P1-01` 候选早于本增量，不能视为已经包含 strip-debug 优化。
- PR #183 的源分支基于官方 `main` `639d6a0`，而官方 main 已合入 #366。若下一镜像直接基于 PR #183 的官方主线，strip-debug 已在基线中，不应重复移植；本隔离补丁主要服务于当前 `huanmeng/main` 77b6 线。
- 官方 `native-4k-bootstrap-capacity.patch` 当前是 16 页，本地 `77b6ba9` 是 22 页；P1 的 48 页是另外的本地改动。PR #183 主线本身不带有本项目 P1 的 48 页改动。

## 建议下一步

1. 先做代码复核，确认是否将本增量并入选定基线。
2. 若并入，使用独立构建目录重建内核及驱动 archives，产出新名称、新摘要的候选；保持 P0-07 基线不动。
3. 再次执行本报告中的 XNU 系列验证和相应主机测试，记录编译命令、退出码与产物 SHA256。
4. 上机前重新确认 PR #183 路线中的 `BootWatchdogPolicy.c` 已去除 `gpu-bundle-system=1`，并保留完整 `vmm-hide` 与 `ReportMemoryException` 禁用项。
