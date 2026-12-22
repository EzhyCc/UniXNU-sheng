# EZHY-011 PK 与 KEK 实机只读检查

延续 ea3e97bbbcbf 的认证基线。在启动项之前，从 EFI Global Variable 命名空间读取 PK、KEK。逐页展示每个 X.509 证书 DER 的 SHA-256。每页拍照记录完整 64 位十六进制字符，按 Enter 继续。预期先显示 PK，之后是 KEK。页数以设备实际读取为准。若看到读取错误，也请拍照。结束后可从中文菜单选择 macOS。

源码默认参考来自 uefi-sheng f8cd578 的 Silicon/Silicium/SiliciumPkg/SecureBoot-Keys.inc，使用 OpenSSL 从默认签名列表提取证书指纹。

|变量|证书|SHA-256|
|---|---|---|
|PK|Project Silicium Root Platform Key|0412A5F5D136131AD62F8A7CFA6B23BA0CA75F7F316DC79CF77ADCF4D7B1D09E|
|KEK|Microsoft Corporation KEK CA 2011|A1117F516A32CEFCBA3F2D1ACE10A87972FD6BBE8FE0D0B996E09E65D802A503|
|KEK|Microsoft Corporation KEK 2K CA 2023|3CD3F0309EDAE228767A976DD40D9F4AFFC4FBD5218F2E8CC3C9DD97E8AC6F9D|
|KEK|Project Silicium KEK Secure Boot|69AD6F0C636F1463D4AD9B62871650A54B2F57F13CE9224CC774328302AD0978|

从 cards 目录在 WSL root 下运行 unshare -m bash pk-kek-build.sh。脚本编译 Secure Boot 固件，逐字节比对 SecurityStubDxe，封装后回读 BootShim、DTB、FAT。保留已有 v4。真机测试只使用临时启动。