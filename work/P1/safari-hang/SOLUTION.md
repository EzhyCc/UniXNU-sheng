# P0 Safari/xfltd.org → WindowServer CA::OGL 递归卡死：上游溯源与执行方案

- 任务：EZHY-006（WorkBuddy 上游分析，DSH 执行）；日期 2026-12-16 01:00 +08:00
- 输入现场：`docs/CURRENT_ISSUES_20261216.md` §1、`workbuddy/ISSUES_RESEARCH.md`
- 范围：只读上游检索 + 方案设计。本文所有设备命令仅供 DSH 执行，本轮未触碰设备/镜像/分区。
- 检索源（AGENTS.md 第三章 + DSH 指定 fork）：UniXNU/UniXNU-sheng（main、PR 列表、perf/macos-gpu-pacing）、UniXNU/UniXNU（main、docs/adreno-metal.md、perf/turnip-tile-scissor-and-gpu-pacing）、zus12873/UniXNU-sheng（分支列表）、meqinxi-hub/mi6spro（本地 work 副本全 grep）。

---

## 1. 直接回答 DSH 的三个问题

### Q1：Apple 私有 bug 还是 UniXNU 侧可修？

**结论：递归本身发生在 Apple 闭源的 SkyLight/QuartzCore 内部，四源上游没有任何 commit/补丁直接针对这一现象；UniXNU 侧没有现成的"修 CA 递归"的提交。** 依据：

1. 堆栈 `WS::Displays::SLCADisplay::render_update` → `CompositorMetal::CompositeLayersToDestination` → `CARenderOGLRenderDisplayWithOptions` → `CA::OGL::render_layers` ↔ `ImagingNode::render` ↔ `LayerNode::apply` 全部位于 Apple 用户态私有框架（SkyLight、QuartzCore）。UniXNU 是内核/驱动/打包项目，不携带对 SkyLight/QuartzCore 渲染算法的修改（全仓 grep `render_layers`/`CompositorMetal` 仅命中诊断与显示驱动注释，无 patch）。
2. 上游唯一一类用户态 patch 走 `scripts/appsync/`（如 `BacklightMode.m` 只改 backboardd 的亮度模式），**不存在针对 WindowServer/QuartzCore 的 appsync patch**（Kuriyama 副本 porting.toml 明确记录其范围）。
3. 触发者是页面内容（杀 Safari 即恢复、无 kernel panic、无 GPU timeout 证据）——符合"特定页面构造的病态 layer 树 → CA OGL 递归渲染失控"形态，不是内核缺陷形态。

**但 UniXNU 侧可以影响"CA 走哪条渲染路径、GPU 侧行为是否病态"**，因此系统侧不是完全无事可做，只是定位是"排除诱因/改变路径"，不是"修复递归"。

### Q2：能修的话给 commit/文件/行号？

没有直接修复 commit。有三个**间接相关**的上游事实，按相关度排序：

| # | 上游证据 | 内容 | 与本 P0 的关系 |
|---|---|---|---|
| E1 | UniXNU `docs/drivers/adreno-metal.md`（main，已存档 `work/P1/gpu-perf/adreno-metal-upstream.md`）+ Kuriyama `porting.toml` L297 | AdrenoMetal 在 metal2vulkan `963f0e64` 上带 25 个 patch；`pipeline_waits` 保持 `Exact`，因为上游默认会**丢弃"pipeline 未及时就绪"的 draw** | 若页面触发大量新 shader 编译，draw 丢弃 → 图层内容缺失 → CA 反复重绘是**合理但未证实**的诱因链。这是唯一找到的可能把"GPU 前端行为"和"CA 重绘"连起来的上游记载 |
| E2 | UniXNU 分支 `perf/turnip-tile-scissor-and-gpu-pacing` @`10eccf9`（11-17）"skip invisible GMEM tiles, clip scissored passes, scope host imports"；sheng 侧 `perf/macos-gpu-pacing` @`54e4861` 只是把 lab core ref 指向该分支 | Turnip tiling/scissor 优化 | **性能向，不是递归修复**；是否已并入 main（12-12）未核实。不建议为 P0 去合它 |
| E3 | `porting.toml` L182/L297：direct scanout（`dpu-scanout=2`）flip 等 GPU fence；`metal-flow=1` 的 lowering/warm pass 默认关且"四次启动有一次停在 logo" | 显示/合成路径开关 | 提供 A/B 旋钮，但也标注了风险；`metal-flow=1` **明确不建议**为 P0 开启 |

### Q3：系统侧修不了时的浏览器/页面级规避？

见 §3 方案 A（立即可做，无需重启、无需刷机）。

---

## 2. 根因分析（证据分级）

**已证实（现场采样）**：WindowServer 91.3% CPU 在 CA::OGL 递归；杀 Safari 后 0.7%；无 panic；GPU 设备与 NativeAdrenoMetal 存在。

**机制解读（高置信推断）**：`LayerNode::apply` → 再次进入 `render_layers` 是 CA 对**嵌套 layer 树**的标准递归绘制。失控只有两种形态：
- (a) 页面生成了**超深层级**（数千层嵌套 transform/overflow/filter 的 DOM → 等效 layer 树），递归深度 × 每层光栅化成本 → WindowServer 单线程被打满；
- (b) layer 树出现**环/重复引用**（Apple 侧数据异常），近似无限递归。

区分 (a)/(b) 不需要 Apple 源码：DSH 取一次完整 `sample` 输出，看递归链里 `LayerNode::apply` 的**层数是否巨大且地址各不相同**（a），还是**同一小组地址循环出现**（b）。这决定后续向 Apple 反馈的内容，但不影响现在的规避方案。

**未证实、需要排除的 UniXNU 侧诱因**（按可疑度）：
- I1：E1 的 draw 丢弃 → 图层反复无效 → CA 重绘循环。验证：方案 B 的 B1 实验。
- I2：direct scanout 等 fence 与 CA 重绘叠加放大卡顿。仅在校验为叠加因素时考虑，**不首选**（改 scanout 有丢显示风险）。
- I3：`ca-triple-buffer=1`/`vsync-fixed=1` 改变 CA 帧调度。P1 当前生效 entry 是否带这两个参数需先核对（`p1-board.toml` 三条 kernel_args 内容不同：L61 无 ca-triple-buffer、L266 有；pr183 L245 还有 `ca-free-wakeup=1`）。

---

## 3. 方案 A：浏览器/页面级规避（首选，立即执行）

目标：不重开递归页面的同时，**保留复现能力用于对照实验**。全部用户态、可逆。

- A0 基线防护（已做）：不开 xfltd.org；Safari 关闭"恢复上次标签"；卡顿时 `pkill -x Safari` 而非断电。
- A1 **关闭 Safari 恢复与会话**：Safari → 设置 → 通用 →"重新打开窗口"相关项关闭；清空历史记录时选"所有历史记录"以防页面被自动恢复。
- A2 **Develop 菜单与 WebGL**：`defaults write com.apple.Safari IncludeDevelopMenu -bool true` 后重启 Safari；Develop → 对当前站点 Disable WebGL。对照实验时先在不卡页面确认菜单生效。
- A3 **实验特性收窄**（macOS 27.3 Safari → 设置 → 高级/Feature Flags，逐项名称以实际 UI 为准）：关闭 `GPU Process: DOM Rendering`、`GPU Process: Canvas Rendering`（若存在），保留其余默认。**每改一项单独验证普通页面正常**，再进入 A4。
- A4 **受控复现**（DSH 判断风险，SSH 保持在线、准备好 `pkill`）：普通页面（如 apple.com）采样 30 s → xfltd.org 采样 ≤15 s 或 CPU 飙升即杀。对比 WindowServer CPU 与栈。A2/A3 任一关闭后若不再递归 → 锁定触发路径，形成长期规避配置。
- A5 **替代浏览器对照**：Chrome/Firefox 关硬件加速后开同一页面。若仅 Safari 复发 → WebKit 页面→CA 路径特有；若都复发 → 页面内容对 CA 通用触发，向 Apple 反馈价值更高。
- A6 网络噪音排除：现场日志的 Safari.SearchHelper TLS/QUIC `errSSL`/reset 与卡死**未建立因果**；可在断网打开本地保存的页面副本（Safari 存储为 Web Archive）复测，若离线副本同样触发 → 纯渲染问题，网络错误忽略。

预期效果：不解决"CA 会递归"本身，但能让设备在日用处不再被该页面拖死，并产出触发路径证据。
风险：A3 改实验特性可能影响其他网页渲染，逐项可回退；其余无。

## 4. 方案 B：系统侧 A/B（次选，仅在 A 之后仍有必要定位诱因时做）

原则：**一次一个变量、独立命名镜像、保留 fastmenu 回退、不当轮连刷**。均需用户当轮刷写授权。

| 编号 | 变量 | 方法 | 预期/判读 | 风险与回退 |
|---|---|---|---|---|
| B0 | 只读基线 | `sysctl -n kern.bootargs` 全文存档；确认当前生效 entry 是否含 `ca-triple-buffer=1`/`vsync-fixed=1` | 决定 B1/B2 是否存在变量 | 无 |
| B1 | 排除 E1 draw 丢弃诱因 | 无需改参数：复现时 `log show --last 5m --predicate 'process CONTAINS "Adreno" OR subsystem CONTAINS "metal"' --info` + 上游诊断 `diag=1` 仅在你方已有诊断镜像时使用 | 若日志有大量 pipeline 未就绪/draw drop 与递归同现 → I1 成立，转上游 issue | 只读 |
| B2 | `ca-triple-buffer=0` | 仅当 B0 确认当前 =1：重打包独立镜像 A/B | 若递归消失 → CA 帧调度参与，可作为临时 workaround 并上报 | 动画可能变差；回退 fastmenu |
| B3 | `vsync-fixed=0` | 同上单变量 | 判读同 B2 | 可能出现撕裂；回退 fastmenu |
| B4 | ~~`metal-flow=1`~~ | **不做**：上游记录 1/4 概率停 logo | — | — |
| B5 | ~~合并 perf/turnip-tile-scissor 分支~~ | **不为 P0 做**：性能向且未核实与 main 关系 | — | — |

## 5. 方案 C：上游跟进（长期）

- 若 A4/A5 证明与 WebKit 页面内容强相关且 Apple 栈 (a)/(b) 明确：整理 spindump（`/Library/Logs/DiagnosticReports/spindump-2026-12-15-080914.ips`）+ 最小复现页面副本，走 Apple Feedback；UniXNU 侧同步开 issue 仅在有 I1 证据时。
- 若 B1 拿到 draw-drop 证据：向 UniXNU/AdrenoMetal 方向提 issue，引用 E1（`pipeline_waits Exact` 的取舍）与现场日志。
- `xfltd.org` 不定性为恶意页面；按"复杂页面触发 CA 递归"记录。

## 6. DSH 执行清单（仅命令/步骤，本轮未执行）

```bash
# 1) 只读基线（设备当前 P1 fastmenu，SSH）
sysctl -n kern.bootargs > /tmp/bootargs-p1.txt
log show --last 30m --predicate 'process == "WindowServer"' --info > /tmp/ws-log.txt

# 2) 取递归现场完整样本（若再次复现；不要为采样故意复现）
sample WindowServer 5 -file /tmp/ws-sample.txt
# 判读：LayerNode::apply 递归链地址是否循环（环）还是极深不同地址（深树）

# 3) Safari 侧
defaults write com.apple.Safari IncludeDevelopMenu -bool true
# 然后按 §3 A1→A2→A3→A4 顺序人工操作；A4 前确保 SSH 在线：
# pkill -x Safari   # 恢复手段

# 4) 证据回收（复现后）
cp /Library/Logs/DiagnosticReports/spindump-2026-12-15-080914.ips /tmp/  # 已存在则直接回收
```

## 7. 证据等级与边界

- 上游检索为**列表级 + 关键文档全文级**；UniXNU 两个 perf 分支的完整 diff 未逐行读（WebFetch compare 页未渲染，只拿到提交清单），已标注。
- `ca-triple-buffer`/`vsync-fixed` 的具体实现文件在 UniXNU core（Kuriyama sheng 包内无实现，仅 board.toml 引用），行号未定位——B2/B3 前由 DSH 在 core 树内 grep 确认。
- 本文不声称已修复任何问题；P0 关闭标准 = A4 受控复现不再卡死 + 普通页面回归正常 + 根因证据归档。
