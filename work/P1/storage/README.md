# 1 TB storage 方案工作区

状态：2026-12-15，只读/离线阶段；**未修改设备 GPT、分区或 Data**。

## 目标

- LUN 0 GPT 中划出约 512 GiB（或 512GB 十进制，待最终锁定）的 `macos` 分区；
- 该分区内计划放置约 455 GiB APFS Data 卷；系统与 APFS 元数据使用其余空间；
- 余下的 `userdata` 留给 HyperOS/Android，Windows 11 ARM 另需启动与驱动方案；
- 用户要求：失败后可以回到可启动系统；当前 GPT、启动镜像和需要保留的用户文件先备份。

## 已解析的降级包基线

从 `work/P1/backup-candidates/pad6spro-downgrade/gpt/` 的 6 个 LUN GPT/rawprogram 提取：

- LUN 0 固定分区（含 `super`，LBA 211008..3094591，11 GiB）之后是 `userdata` 起点 **LBA 3,094,592**。
- 降级包里的 LUN 0 GPT 将 `userdata` 作为零长度占位（last < first），不能当作当前 1TB 平板的实际 GPT。
- Fastboot 早前报告当前 `userdata` 大小 `0xF2DABBB000` B = 254,651,323 个 4 KiB 扇区（971.42 GiB）。
- 仅用于估算：`3,094,592 + 254,651,323 - 1 = 257,745,914`。实际最后可用 LBA、备份 GPT LBA、当前条目的边界必须在设备上只读核对。

候选切分（均在上述估算上；正式值待实际 GPT 核对）：

| 方案 | macos 分区 | 剩余 userdata |
|---|---|---|
| 512 GiB | LBA 123,528,187..257,745,914 | LBA 3,094,592..123,528,186，约 459.418 GiB |
| 512 GB（十进制） | LBA 132,745,915..257,745,914 | 约 494.581 GiB |

## 下一步：只读读取实际 LUN0 GPT

已准备一个临时 Linux log-reader 启动镜像，仅通过 `fastboot boot` 使用，不刷分区、不挂载 UFS、不写 GPT：

- 原始 Linux reader：`reader-v0.img`，SHA256 `37b0884e5a420726359ef8992962842dcd550c105d602b6d14e7a5ecbd953638`
- Reader payload：`reader-payload.img`，SHA256 `f7d2c9cfdfb8d364106f36b9cdd7c1f987fa121643d0947a2c1796ddf32f1843`
- 使用当前高 bank UEFI 包装的 v0：`reader-boot-v0.img`，SHA256 `4355ae3980c961be7c9d422e7f3c00d5d397b68393302c20eede1d7a21cb1ec6`
- **临时 boot v4 镜像**：`reader-boot-v4.img`，19,828,736 B，SHA256 `c2309e5c02924d781d69125d534a6716d9ba0c85934c33a8d9ee1ae82055f418`

reader 的 `unixnu.toml` 为 `type = "linux"`，init 只读取块设备并向 USB CDC ACM 暴露 shell；5 分钟后自动调用 `rebootbl` 返回 Fastboot。它会在 Linux 下重新枚举为 USB serial，不保持 Fastboot。

读取目标：`/dev` 中最大的 UFS LUN（即 LUN 0），读取 GPT 头和条目的 `first_usable`、`last_usable`、`backup_lba`、`userdata` 边界，以及 `userdata` 后的空闲/未用区域。**只执行只读命令。**

## 02:43 首次只读启动尝试

- `fastboot boot reader-boot-v4.img` 成功返回 `Sending/Booting OKAY`，没有刷写分区。
- 但 UEFI 最终装载了当前 `vendor_boot` 里的 macOS payload（设备重新上网，`<TABLET_LAN_IP>` 可 ping；没有出现 Linux USB serial），没有进入 Linux reader；实际 GPT 尚未读取。
- 原因判断：boot 镜像的 UEFI payload 与已安装 vendor_boot payload 同时存在，UEFI 选择了 vendor_boot 的 macOS 项。
- 已准备第二个**直接 Linux v4**候选，绕过 UEFI/vendor_boot：`reader-direct-v4.img`，17,661,952 B，SHA256 `40c0d2f2775281cf598113503599eb95394d07164e8c5c5ac93e1aa3e335d441`（Linux kernel 16,897,111 B + reader initrd 755,357 B）。等待再次 Fastboot 后只做 `fastboot boot` 尝试。
- 第二次直接 Linux v4 `fastboot boot` 返回 `Sending/Booting OKAY`；随后设备黑屏，Windows 未出现 USB serial，也没有 Fastboot/网络。未刷写任何分区，实际 GPT 仍未读取。该只读 Linux 路线暂停，不以重复黑屏启动替代。用户按电源键重启后应回到当前 macOS；恢复后改用更可靠、带可见输出的诊断方式。

## 备用诊断：使用现有 macOS/UEFI 链读取 GPT

Linux reader 两次尝试都未取得 GPT，已停用该路线。已构建一个临时诊断 vendor_boot，只在内核参数末尾加 `native-ufs-probe=9`，其他内容保持当前 14 GiB 候选不变：

- `vendor_boot-gptsurvey.img`，100,663,296 B，SHA256 `3c14e6ed39c29293a89358a138a0eda465171cc6efd8e5a621df6dadbab4d325`
- kernel、ADT、Data seed 的 SHA256 均与当前 `candidate14` 一致；无 `data-reset`。
- 固件中的 `NativeUfs::adoptAndRead(9)` 只读取 LUN 0 GPT 头和条目，随后 `panic` 显示 `cur/backup/usable/elba` 和分区表；不写 GPT、不写 Data。它需要临时写入 `vendor_boot` 和 `vendor_boot_a`，恢复镜像为 `../memory16/candidate14/vendor_boot-14G-39612E4C.img`。当前尚未写入。

## 03:08 录像复核与恢复状态

- 录像中约 9–15 秒明确显示 UEFI 菜单 `14G GPT Survey K-39612E4C`，并选择了该项；说明诊断 vendor_boot 已加载。
- 随后画面是正常的 XNU 启动日志并进入 macOS；整段录像没有出现 `NATIVE_UFS gpt LUN0 hdr` / `cur=... backup=...`。证明 `native-ufs-probe=9` 没有实际生效，实际 GPT 仍未读到；该探针路线停止。
- 多次诊断启动后 bootloader 将 slot a 标记为 `unbootable`。已恢复正常 `vendor_boot`/`vendor_boot_a` 并执行 `fastboot set_active a`（slot-unbootable:a 恢复为 no），设备重新回到 macOS 且网络可见。
- 厂包 `gpt_both0` 显示正常 GPT 的备份头位置是 `last_usable + 5`（4 扇区条目区和 1 扇区备份头）。在 Fastboot 报告的 userdata 971.42 GiB 基础上暂推：userdata first 3,094,592、last 257,745,914、backup LBA 257,745,919；实际值仍需后续只读验证，目前仅作离线方案输入。

## 后续

1. 用实际 GPT 核对上面的 LBA 与备份 GPT 位置；
2. 生成候选 GPT，保存原 GPT/启动镜像/当前可识别用户文件；
3. 准备 ShengUfs `macos` 查找补丁、455GiB Data seed/root manifest 和新的 vendor_boot/kernel；
4. 审核通过并取得当轮授权后才写入；本阶段不执行。
