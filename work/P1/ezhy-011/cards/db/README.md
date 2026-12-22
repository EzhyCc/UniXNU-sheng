# EZHY-011 UEFI db 只读诊断

同一认证固件基线 378121b26b69。启动后逐张显示实际 db 中所有 X.509 条目的 DER SHA-256 指纹。每屏拍照后按 Enter，全部看完自动回到中文菜单，键盘可用时暂停原倒计时。实际 db 也可能包含非证书条目，本页只列证书。GetVariable 失败或列表无法解析会明确提示。测试不需要选择 HyperOS。

默认参考（并非设备读数）

- Microsoft Windows Production PCA 2011 — E8E95F0733A55E8BAD7BE0A1413EE23C51FCEA64B3C8FA6A786935FDDCC71961
- Windows UEFI CA 2023 — 076F1FEA90AC29155EBF77C17682F75F1FDD1BE196DA302DC8461E350A9AE330

来源 SiliciumPkg/SecureBoot-Keys.inc。用 OpenSSL 解析 DER 并取得指纹。构建在既有 auth 隔离层之上执行 unshare -m bash db-build.sh，构建脚本校验 SecurityStubDxe.efi 与 auth 完全一致，原 BootShim、DTB 和 FAT 原样回读校验。