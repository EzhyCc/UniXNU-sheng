# EZHY-011 HyperOS 认证诊断

基于 3c9d6fa4d43c 实机 LoadImage 0xF。WSL root 在 cards 下运行 unshare -m bash auth-build.sh。依赖原隔离层 run.IBT0dx 与 EZHY-010。auth.py 只增加读取和显示，未改信任库、执行策略或原厂内核。

## 屏幕记录

选择小米澎湃 OS，记录状态行全貌。SB 是 SecureBoot，SM 是 SetupMode，DB 是 db 变量字节数，none 表示不存在，? 表示读取不确定。A 是本次 LoadImage 若恰新增一条 EFI 执行记录时的原始 Action，99 是未取得独立记录。A0 表示未分类，不表示认证成功。DB 长度不能证明信任了某张证书。

## 静态核对

SiliciumPkg/SecureBoot-Keys.inc 中 PcdDefaultDb 的 EFI 签名列表用 openssl x509 -inform DER -noout -subject 解析，包含 Microsoft Windows Production PCA 2011 和 Windows UEFI CA 2023。它们不代表实机当前 db。原厂内核 PE 证书表为空。mu_basecore-8f10084c/SecurityPkg/Library/DxeImageVerificationLib/DxeImageVerificationLib.c 的未签名路径同时核对 db 和 dbx。AutoGen.h 三项介质策略均为 0x04。若无现有信任链认可的镜像，需要正式签名来源或平台所有者的受信构建流程。诊断版本不能据此标为已启动。