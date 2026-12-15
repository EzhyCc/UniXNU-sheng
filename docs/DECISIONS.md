# 技术决策记录

## 2026-12-15 02:30：1TB 目标为单 `macos` 分区；破坏性步骤须具备恢复路径

- 口径：`971.42 GiB` 是 `userdata` 分区大小，不属于 RAM，也不等于整块 UFS 容量。目标是在 LUN 0 的 GPT 中划出约 512GB 的 `macos` 分区，APFS Data 卷约 455GiB 位于该分区内；其余 userdata 留给第二个系统。现有 mi6spro 方案是 HyperOS/Android + macOS；Windows 11 ARM 另需启动和驱动方案。
- 用户已在 2026-12-15 明确要求 1TB 分区操作要能恢复。旧记录中“备份/还原不再是前置”只适用于此前的内存/触控实验，不再覆盖会写入分区或 GPT 的 1TB 操作。
- 最低验收回退：失败后可回到可启动的 15.22GiB macOS（保留当前 boot images/P0-07 与可恢复 GPT）；若需恢复现有已安装应用和用户文件，另外准备平板之外的数据备份。未完成回退方案与当轮明确授权前，不执行 GPT/分区/Data 写入。

## 2026-12-15 01:50：高 4 GiB bank 修复并真机识别到 15.22 GiB

- 真机验证表明 14 GiB window、ADT 和 48 页内核可正常启动，但当前 `uefi-sheng` 的 `MemoryMapLib.c` 把补全 DRAM 的上界截在 `0xb00000000`（12 GiB 机型顶部），导致 16 GB 机型高 4 GiB bank 未进入 UEFI conventional map。
- 选择做最小 UEFI 修复：仅把该上界接到 `0xc00000000`；未改动 XNU 内存模型、ADT window 或 vendor_boot。修改在隔离 worktree `dsh/EZHY-002-highbank`，只写 boot_a 后真机启动到桌面，内存 15.22 GB，usable 明确增加 4 GiB。
- 这证明容量识别路径已成立，但不等于长期稳定；正常重启、高内存压力、外设和温控仍需单独验收。保留 `candidate14`（11.22 GiB）作为回退。

## 2026-12-14 22:36：14 GiB 离线候选成形；备份/还原不再是前置

- 用户要求以现有 UniXNU/DarwinBoot managed-window 为主、先完成 14 GiB 离线候选。已完成 `EZHY-002-MEM14-OFFLINE-01`：UEFI 上限 16 GiB、ADT 14 GiB/floor `0x880000000`、64 个 excluded 槽、16 个 outside 槽、复用 48 页内核；产物与校验见 `work/P1/memory16/candidate14/`。这仍只是离线构建，不改变“唯一有详细真机验证记录的基线是 P0-07”的事实。
- 用户明确表示不考虑还原/备份，可从头重来，并称 Pad6sPro 降级小包可作为最新可用重装来源。因此 1 TB 的后续决策不再把“先完成全量备份”作为技术前置；仍必须先核对 UFS/GPT、给出分区/seed 方案并在当轮取得设备写入授权。
- 当前候选的启动链按“boot 分区 UEFI + vendor_boot payload”成对准备。`boot_a` 现用内容与本候选的对应关系未证明，不能只替换 vendor_boot 或只替换 loader；真机测试前必须固定这一关系与回退目标。

## 2026-12-14（21:40 修订）：以现有 UniXNU 实现为主，借鉴 mi6spro 的 16GB/1TB 方案

- 决策原则（用户）：以当前项目已有的 UniXNU/PR183 内核、已验证基线和 Data 保管方式为主；借鉴 `meqinxi-hub/mi6spro` 的成熟做法实现 16GB 内存和 1TB 空间，不整体切换到别的项目版本。
- 16 GB 的对照：mi6spro 通过 kShimC 的 memory overlay、给旧 `sheng-uefi` 打 `ddr_size` 跳过补丁、48 页 bootstrap，并采用 kShimC 的 boot_a/boot_b 链。我们当前 `uefi-sheng` 源码的 `MemoryMapLib.c` 已经有 `DdrSize==0` 容错和多 memory 节点处理，因此不照搬该二进制补丁；当前 10.36 GiB 的主因是本项目 DarwinBoot 的 9 GiB managed window 配置及 22 页内核容量。
- 下一候选：保留我们的 managed-window 机制和 PR #183 路线，把 XNU 的 48 页 bootstrap、loader/generator 的 16 GiB 上限、ADT 的 14 GiB window（floor `0x880000000`，覆盖 bank1 与高区间）作为同一候选；低 bank 继续沿用 outside adoption。按已知空闲区间计算理论上限约 15.275 GiB，实际可见值尚待构建和实机确认。
- 借鉴边界：只借 48 页容量方案、把全部可用物理内存交给内核的目标，以及 1 TB 的 `macos` 分区/455GiB Data 设计和 ShengUfs 查找补丁；不引入 mi6spro 的旧内核整体替换，不套用它的二进制偏移补丁。若我们自己的 14 GiB 主 window 在 bank1 稳定性上失败，才考虑用 kShimC/sheng-uefi 作为仅启动内存 handoff 的适配层，内核仍用我们的。
- 1 TB：按 mi6spro 使用 GPT `macos` 分区（约 512GB）和约 455GiB APFS Data，并采用 ShengUfs 的 `macos` 分区查找补丁。仓库中没有创建/缩小分区的脚本，512GB 分区是前置条件；当前设备的 `userdata` 仍约 971.42GiB，Fastboot 也没有返回 `macos` 分区变量。分区和 455GiB seed 需另立方案，不应视作已完成。后续用户已明确取消备份/还原前置（见上一节）。
- PR #183 的 BootWatchdog 修复与本内存候选独立处理；上机材料完成静态/构建验证后再定。该方向不改变 P0-07 已验证基线和 Data；不执行刷机、repack 或分区写入。

## 2026-12-14：PR #183 路线与 GPU bundle 防护

- 决策来源：用户明确要求下一阶段按 PR #183 的路线推进，同时注意群友反馈的 `gpu-bundle-system=1` 问题。
- DSH 只读核对：PR #183 源分支 `48e6ba4` 的 `package/BootWatchdogPolicy.c` 确实包含 `gpu-bundle-system=1`。该参数相对其官方 `main` 基线并非 PR #183 新增；它已存在官方基线中。相对本地已知可用的 `huanmeng/main` `25d8b33`，官方基线还缩窄了 `vmm-hide` 列表并缺少 `com.apple.ReportMemoryException` 禁用项。
- 已知风险：上游记录显示 macOS 27.3 使用 `gpu-bundle-system=1` 后，`/Library/GPUBundles` 路径会导致 WindowServer 拿不到 Metal 设备，并在 `WSSystemCanCompositeWithMetal` 处中止；上游记录的结论是“保持关闭”。
- 本地修复方向与群友反馈一致：以 `huanmeng/main` 的 `BootWatchdogPolicy.c` 为基线，去掉 `gpu-bundle-system=1`，恢复完整 `vmm-hide` 列表和 `ReportMemoryException` 禁用项，同时保留本地已有的 `platform-sleep=1`、`gop-timed-present=1` 等已知设置。
- 本决策只确定路线和防护条件，**不表示 v8 镜像已经由 DSH 验证**。任何 PR #183 派生镜像在构建前须核对 `BootWatchdogPolicy.c`，在实机验证前须确认启动参数中没有 `gpu-bundle-system=1`，并验证 WindowServer/NativeAdrenoMetal 正常。
- 不整体覆盖其他 PR #183 改动；不把本地既有内存/GPU 调优与 PR #183 无差别混用。相关失败记录见 `FAILED_ATTEMPTS.md`。
