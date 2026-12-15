#!/bin/zsh
# EZHY-003 Wi-Fi 实机只读采集脚本（macOS / arm64，设备 sheng）
# 用途：在平板 macOS 终端采集无线链路基线，供离线对照与定位“网速慢”。
# 边界：本脚本全部为只读命令；不改网络配置、不切换频段、不写分区、不刷镜像。
# 用法：
#   chmod +x measure-wifi-readonly.sh
#   ./measure-wifi-readonly.sh
# 输出：当前目录下 wifi-readout-<时间戳>/ 内的文本片段；把整个目录回传归档。
# 对照：请在同一热点、同一时段，用另一台已知正常的设备记录测速结果一并回传。

set -u
STAMP=$(date +%Y%m%d-%H%M%S)
OUT="./wifi-readout-${STAMP}"
mkdir -p "${OUT}"
echo "[*] 输出目录: ${OUT}"

section() {
  local name="$1"; shift
  echo "===== ${name} =====" | tee -a "${OUT}/summary.txt"
  "$@" 2>&1 | tee "${OUT}/${name}.txt"
  echo "" | tee -a "${OUT}/summary.txt"
}

echo "[*] 系统与时间"
{
  date
  sw_vers
  uname -a
  scutil --nwi
} > "${OUT}/system.txt" 2>&1

# 1. 接口与地址（en0 通常为 Wi-Fi；若接口名不同，按 ifconfig 实际结果补充）
section ifconfig-en0 ifconfig en0
section ipconfig-en0 ipconfig getifaddr en0
section ifconfig-awdl0 ifconfig awdl0

# 2. 无线链路详情：SSID/BSSID/频段/信道/带宽/PHY/RSSI/噪声
section airport-data system_profiler SPAirPortDataType
if [ -x /System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport ]; then
  section airport-i /System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -I
else
  echo "airport 工具不可用，跳过；以 system_profiler 为准。" > "${OUT}/airport-i.txt"
fi

# 3. 链路计数与 TCP 重传统计（慢链路常表现为高重传/丢包）
section netstat-iface netstat -I en0 -b
section netstat-tcp netstat -s -p tcp

# 4. 电源与断言（省电策略可能影响无线吞吐）
section pmset-g pmset -g
section pmset-assertions pmset -g assertions

# 5. IOreg 无线相关节点（驱动名、固件、链路状态属性）
ioreg -l 2>/dev/null | grep -iE 'airport|80211|ath12k|wifi|wcn7850|wlan' | head -120 > "${OUT}/ioreg-wifi.txt" 2>&1
echo "[*] ioreg 无线节点已写入 ioreg-wifi.txt"

# 6. 吞吐与响应度（macOS 自带；耗时数十秒，属只读测量）
echo "[*] 运行 networkQuality（只读上下行测量）..."
networkQuality -v > "${OUT}/networkQuality.txt" 2>&1 || echo "networkQuality 不可用或失败，见日志" >> "${OUT}/networkQuality.txt"

# 7. 近 15 分钟无线相关日志片段
log show --last 15m --predicate 'subsystem CONTAINS[c] "airport" OR subsystem CONTAINS[c] "Apple80211" OR process CONTAINS[c] "wlan"' \
  --style compact > "${OUT}/log-wifi-15m.txt" 2>&1 || echo "日志提取受限，见文件" > "${OUT}/log-wifi-15m.txt"

# 8. 睡眠/唤醒对照提示：若方便，可在休眠前后各跑一次本脚本，对比两份输出的链路状态。
cat <<'EOF'

[*] 采集完成。请回传：
    1) 本目录全部文本；
    2) 同热点另一台设备同一时段的测速结果（上下行/信号）；
    3) 若刚发生过休眠唤醒，注明本次采集是唤醒后多久。
[*] 本脚本未修改任何系统配置或分区。
EOF
