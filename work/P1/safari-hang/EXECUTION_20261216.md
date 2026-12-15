# EZHY-006 DSH 执行记录（方案 A + B0）

时间：2026-12-16 00:45–00:50 +08:00（平板本地日志为 2026-12-15 08:45–08:50 PST）  
环境：P1 fastmenu 当前 boot；macOS 27.3（26C5035r）；Safari 27.3；SSH 在线。  
来源方案：`work/P1/safari-hang/SOLUTION.md`。

## B0：只读 bootargs

`sysctl -n kern.bootargs` 已保存，关键项：

```text
vsync=120 dpu-scanout=2 ca-triple-buffer=1 gpu-metal=1 gpu-dcvs=1 gpu-addon=1
```

- 当前有 `ca-triple-buffer=1`；
- 当前**没有** `vsync-fixed=1`；
- 因此 B2 有变量可测，B3 当前无变量可测。
- `gpu-bundle-system` 未启用；GPU 栈仍是 NativeAdrenoMetal。

## A1：Safari 会话恢复关闭（保留）

在平板上执行并回读：

```text
defaults write -g NSQuitAlwaysKeepsWindows -bool false
defaults write com.apple.Safari NSQuitAlwaysKeepsWindows -bool false
defaults write com.apple.Safari NewWindowBehavior -int 0
defaults delete com.apple.Safari OpenWindows
defaults write com.apple.Safari IncludeDevelopMenu -bool true
```

回读：`NSQuitAlwaysKeepsWindows=0`、`NewWindowBehavior=0`、`IncludeDevelopMenu=1`；`OpenWindows` 键已删除。Safari 已终止，当前 WindowServer 0.7% CPU。

说明：删除 `OpenWindows` 会清掉 Safari 上次窗口会话；这是为避免恢复 xfltd 标签，未删除历史记录或其他 Safari 数据。

## A2/A3：WebGL 与 GPU Process 实验项（已测试，未生效，已回滚）

先尝试通过 defaults 设置：

```text
defaults write com.apple.Safari WebKitPreferences.webGLEnabled -bool false
defaults write com.apple.Safari WebKitPreferences.webGL2Enabled -bool false
```

随后在 A2 测试仍卡后继续设置：

```text
defaults write com.apple.Safari WebKitPreferences.UseGPUProcessForDOMRenderingEnabled -bool false
defaults write com.apple.Safari WebKitPreferences.UseGPUProcessForCanvasRenderingEnabled -bool false
```

两次测试都没有消除 xfltd 页面的 WindowServer 高 CPU。测试结束后已删除上述四个键，恢复默认；保留 A1 和 Develop 菜单。

## A4：受控复现（带本地 watchdog）

watchdog 在平板本地每秒记录 WindowServer CPU；`>=80%` 连续 10 秒自动 `pkill -x Safari`。测试期间 SSH 始终在线。

| 页面/配置 | WindowServer CPU 采样 | safari 进程 | 结果 |
|---|---|---:|---|
| apple.com，A1+A2 后 | 6.3 → 51.2（启动尖峰）→ 0.9 → 0.7 → 1.7 | 运行至测试结束 | 正常，未触发 watchdog |
| xfltd.org，A1+A2（WebGL=false）后 | 47.3 → 68.4 → 72.7 → 70.2 → 68.5 → 71.0 → 72.8 → 68.8 → 67.5 → 65.1 → 68.8 | 持续运行 | 35 秒内持续 65–73%，未自动杀；测试结束手动 `pkill` |
| xfltd.org，A1+A2+A3 后 | 41.0 → 78.5 → 65.6 → 67.8 → 67.1 → 85.0 | 持续运行 | 仍持续偏高；未自动杀；测试结束手动 `pkill` |

结论：

- **页面级问题确认**：普通页面启动尖峰后会回落；xfltd 页面会把 WindowServer 持续压在 65–85% CPU，即使关闭会话恢复、WebGL defaults、GPU Process DOM/Canvas defaults 仍然存在。
- A1/A2/A3 这组通过 defaults 的配置**不足以解决**；A2/A3 的 WebGL/实验项可能未被 Safari 27.3 按预期读取，也可能该页面触发的是另一条 CA 路径。
- 测试期间没有再次发生 91% 长时间完全卡死；原因是 watchdog 限时测试并在 35 秒手动终止 Safari，没有让页面长期停留。不能把这当成问题已修复。
- 当前系统已回到 Safari 关闭、WindowServer 0.7% CPU；无需重启。

## 结论与下一步

- A 方案暂未形成可宣布的规避；仍需 WorkBuddy/上游核对 Safari 27.3 的 **Feature Flags 实际持久化键名与 UI 行为**，以及是否有 WebKit/CA 参数能影响 `CA::OGL::render_layers` 递归。
- B2 候选（`ca-triple-buffer=0`）尚未构建/刷入；按方案需要用户当轮授权 + Fastboot。B3 因当前无 `vsync-fixed` 变量不适用。
- A5 替代浏览器对照尚未做；当前 `/Applications` 可见应用清单尚未核对到 Chrome/Firefox。
- 设备当前仍为 P1 fastmenu；未改 root/Data/分区；PR #183 hybrid 仍保持回退状态。
