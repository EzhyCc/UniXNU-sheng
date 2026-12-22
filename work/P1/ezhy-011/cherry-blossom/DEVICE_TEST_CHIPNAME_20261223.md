# EZHY-011 樱花启动器 + 芯片名称候选真机验证（2026-12-23 00:47 +08）

## 镜像

- 候选：`ezhy-011-cherry-blossom-chipname.img`
- 大小：115,118,080 B
- SHA-256：`5e7654798254f53f9055edb99c9ef96a28a9675590419622f70f2a3689cb46fe`
- 基线：`ezhy-011-cherry-blossom.img`（SHA-256 `9c2d5913891335586fcae78d164425bffb318cabe0df17c4216a28a1052e56b3`）
- 改动：只在镜像内 macOS payload 的 ADT `/product` 节点添加 `product-soc-name = "Qualcomm Snapdragon 8 Gen 2"`；ADT 19328 → 19392 B，SHA-256 `d72231e4cb7f93fb972ae3e7790dd670ea2bb7b2016bc5db69f292768ca252a4`。
- 校验：选择器 + OS4 内核主体、UEFI FD、DTB、启动器菜单配置和 payload 其他文件逐字节保持不变，详见 `ezhy-011-cherry-blossom-chipname.verification.json`。

## 刷写记录

- 设备：`d48878fe`
- `fastboot getvar product`：`sheng`
- `fastboot getvar current-slot`：`a`
- 主机复核候选 SHA-256：与上面一致
- `fastboot flash boot_a ezhy-011-cherry-blossom-chipname.img`：
  - Sending 'boot_a' (112420 KB) OKAY [2.840s]
  - Writing 'boot_a' OKAY [0.045s]
  - exit 0，总耗时 2.969 s
- `fastboot reboot`：Rebooting OKAY
- 只写 `boot_a`；未写其他分区、Data、旧 root、vendor_boot、GPT，未执行 set_active。

## 真机结果（SSH 只读）

- `sw_vers`：macOS 27.3，Build `26C5035r`
- `kern.boottime`：`1797957913`（本次重启），`uptime` 显示 28 秒
- `system_profiler SPHardwareDataType`：
  - Model Identifier: `Mac17,11`
  - **Chip: Qualcomm Snapdragon 8 Gen 2**
  - Total Number of Cores: 8
  - Memory: 15.11 GB
- `ioreg -l`：`"product-soc-name" = <"Qualcomm Snapdragon 8 Gen 2">`

## 未验证/边界

- SSH 只能确认系统启动和芯片属性，无法确认樱花启动器菜单画面、文字和 15 秒倒计时的目视效果；需用户目视确认。
- 本次未验证其他分区或长期稳定性。
- 回退：仅在 Fastboot 中把 `boot_a` 刷回 `ezhy-011-cherry-blossom.img`（`9c2d5913…`）。
