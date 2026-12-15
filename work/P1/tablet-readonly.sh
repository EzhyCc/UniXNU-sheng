set -e
test $(uname -m) = arm64 || { echo 'STOP: run on the tablet, not the x86_64 build VM'; exit 1; }
sysctl hw.memsize hw.machine hw.model
sysctl kern.boot_payload_memory
ioreg -p IODeviceTree -n chosen -r -l -w0 | grep -E 'darwinboot-memory|memory-map'
ioreg -p IODeviceTree -n memory -r -l -w0
ioreg -p IODeviceTree -n product -r -l -w0 | grep -E 'product-soc-name|model'
diskutil list
df -h /System/Volumes/Data
sysctl kern.unixnu_power_mode
pmset -g batt
