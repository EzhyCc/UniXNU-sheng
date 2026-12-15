# 项目实际状态（2026-12-14）

自主项目编号：未指定。设备代号：`sheng`。目标：稳定运行 macOS，并最终与 Windows 11 ARM64 或澎湃 OS 4 构成可日用双系统。

## 已经有实机依据

- P0-07 `work/P0-07-Auto3s-vendor_boot-BB001468.img`：用户确认从 macOS 桌面正常重启后，无人操作返回桌面。SHA256 `ae98be6925fcfa5a6ee45cd61b557d13e3c8591e2aea4700cbd7b2bb69b422a5`。保留为已验证启动基线。
- 用户确认触屏、扬声器、麦克风和合盖唤醒基本可用；充电曾达到 100%。这些是单次功能反馈，不等于长期稳定性或新包回归通过。
- 2026-12-15：在 P0-07/P1 链上写入 14 GiB managed-window ADT、48 页内核和 16 GiB loader 上限的候选（`candidate14`），启动后内存从 10.36 GiB 提升到 11.22 GiB；再修正 UEFI 的补全上界 `0xb00000000 -> 0xc00000000` 后，启动到 macOS 桌面，“关于本机”显示 **15.22 GB**，`hw.memsize=16,344,924,160` B，`usable=0x37a4fc000`。这证明高 4 GiB bank 已真机可见；正常重启、压力和长期稳定性仍待验收。
- 键盘可输入但映射及输入法切换有问题；Wi-Fi 可用但网速慢。低功耗及负载变化后充电恢复、温度下降，正常模式长期表现待测。

## 仅完成构建或离线验证

- VM 内核构建成功：`work/P1/vm-results/kernel.macho`，143966208 字节，SHA256 `f1e3d87ac0ab421dd4f99ba5a0db121acda70136e66ce27537d66d5258eb84c2`；二进制页表 48 个 4 KiB 页，80 个 fileset 条目。证据：`work/P1/vm-results/verification.json`、`kb.log`。
- P1-01 Chip48 候选：`work/P1/P1-01-Chip48-vendor_boot-39612E4C.img`，SHA256 `92554526a6222097a834f093d0dc14f216280685bbb6bf9a2a05402148c08aca`。芯片名称已放入 ADT；9 GiB owned window 保持原状；**未刷入、未实机验收、未解决 16 GB 容量**。证据：`work/P1/candidate/manifest.json`、`work/P1/README.md`。
- 主机侧 19 项驱动模型检查通过：`work/P1/recheck.3VJHQC/status.txt`。该结果不证明实机驱动、吞吐或续航。
- EZHY-002 的 14 GiB managed-window 离线候选（`work/P1/memory16/candidate14/`）：UEFI loader `aebcd95e...`、vendor_boot `41714c0a...`、P1 48 页内核 `d2de0593...`、14 GiB ADT `0491089d...`，静态校验通过；**未刷写、未实机验证**。详见 `work/P1/memory16/REPORT.md` 与候选 `README.md`。

## 未完成

- 内存容量已从 10.36 GiB 提升到 15.22 GiB（14 GiB window、usable 13.911 GiB、高 4 GiB bank 已进入 UEFI 图）。普通重启后仍为 16,344,924,160 B；10 GiB 分配测试完成。一次重启后的启动出现触控失效，再次重启恢复；用户决定暂不主动复测，按已知疑点记录，复现时再查。外设、温控和长期稳定性仍待验收。
- 设备标称 1 TB；`userdata` 分区约 971.42 GiB，macOS Data 当前约 210 GiB。用户现要求 1TB 分区步骤具备可恢复路径；仍需核对 LUN0 实际 GPT/Data store，制定 512GB `macos`/455GiB Data 的创建、备份与回退方案。
- 芯片显示实机验证、Wi-Fi 吞吐与修复、键盘映射/输入法、温控和充电长期回归、账号首次初始化与手动登录、GPU 加速量化及双系统切换验收均未完成。

## 源码与记录位置

本地共享目录的 Git `master` 截至本次检查没有提交，文件未跟踪；不能以此否定独立源码仓库历史。此前在 WSL 记录到 UniXNU `77b6ba9f91412f4956ebbbb089c567cbd88dbff8`、设备仓库 `25d8b33d33b6cc6dc2d2e89f2f6f9289558c9116`，且有未提交修改。VM 构建源码与 WSL 检出未证明逐字节相同。每次动代码前重新核对各自 HEAD、diff 与交接。

阶段细节见 [NEXT_STEPS.md](NEXT_STEPS.md)、[ACCOUNT_INITIALIZATION.md](ACCOUNT_INITIALIZATION.md) 和 [HANDOFF.md](HANDOFF.md)；较早的 `../HANDOVER.md` 仅供历史溯源。
