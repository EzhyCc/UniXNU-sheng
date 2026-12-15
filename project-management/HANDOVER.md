# 接手评估：小米 Pad 6S Pro · macOS 27.3（sheng）

> 2026-12-14 · 基于对项目目录、WSL 构建区、镜像二进制的独立核验，而非既往记录的自述。

---

## 一、结论先行

**这个项目其实已经成功了。** 平板能进 macOS 桌面、能正常重启、触屏 / 扬声器 / 麦克风 / 合盖睡眠都通了（证据见 `work/P1/README.md`），且 `P0-07` 镜像是自洽可引导的。

**上一轮卡在"锁屏密码"是一次自己制造的偏离**：换了一个打包谱系（`boot.img` v4），却没有同步改内核里的 `VROOT KEY`，导致内核根本没挂载打包进去的 Data seed，退回去用了设备上那份持久化 Data —— 于是要求输入一个谁也不知道的密码。

**第一件事不是继续找密码，而是把设备恢复到 P0-07 / P0-02 那条已知可用的路上。**

---

## 二、我核验过的事实（可复现）

### 2.1 P0-07 镜像自洽，能挂载自己的 seed

```
镜像      P0-07-Auto3s-vendor_boot-BB001468.img
大小      100,663,296 B
sha256    ae98be6925fcfa5a6ee45cd61b557d13e3c8591e2aea4700cbd7b2bb69b422a5
格式      vendor_boot（magic VNDRBOOT）

payload   kernel.macho      143,966,208 B  crc32=0xbb001468
          scratch-data.img   21,897,360 B

seed UUID          AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0
内核含该 UUID       1 处     ✅
内核含原始 UUID     0 处     ✅   原始值 79157BD4-6A8C-45D6-A0EB-11FEA89BDE46
结论                seed 会被挂载
```

`unixnu.toml`：`timeout=3`、`default=xnu`、`data-persist=2`、`native-ufs-root=1`，args 带 `-v vc-text=1 debug=0x14e`（**verbose**），**不含** `data-reset` / `log-reserve` / `acm_fastsim`。

### 2.2 两套互不兼容的打包谱系

| 谱系 | magic | 产物 | 落地分区 |
|---|---|---|---|
| **vendor_boot 链** | `VNDRBOOT` | `P0-06`、`P0-07`（96 MiB） | `vendor_boot` |
| **boot.img 链** | `ANDROID!` v4 | `P0-01`…`P0-05`、`p0-pack.py` 产物（19–201 MB） | `boot_a`（0xC000000 = 192 MiB 上限） |

**上一轮的 `r33`–`r39` 全属第二条链**，且用 `C:\SGL\images\r23-uefi16g-packed.img` 当模板、`make-bootimg-v4.py` 合成，内核来自另一份 `unixnu-huanmeng` 拷贝 —— **不是** `p0-pack.py` 打过 VROOT 补丁的那个内核。

### 2.3 上一轮的 seed 与 P0-07 的 seed 是同一个文件

```
5f4b461f02c7bdda944d4b68e390f60a54511d9e3cf3f525d12696c0fd1f2d4a  /root/sheng/p0-work/seed39
5f4b461f02c7bdda944d4b68e390f60a54511d9e3cf3f525d12696c0fd1f2d4a  /root/su/data.dbr
```

即：上一轮塞进 `r37` / `r38` / `r39` 的 seed **内容是对的**，错只在容器（内核 VROOT 没指向它）。

### 2.4 seed 内部明文核验（无需挂载 APFS）

DBRDISK1 是**零页省略**容器，不是压缩容器（`drivers/DarwinBoot/Test/packed_ramdisk.py`：`regions` / `data_ranges` / 零页 extent 表），所以内部文件以明文存在，可直接检索：

```
magic      DBRDISK1  ver=1  page=4096
logical    225,485,783,040 B = 210.00 GiB      ← 与 --gib 210 一致
extents    7

autoLoginUser  →  "unixnu"      ← 自动登录目标
/Users/unixnu                   ← 家目录存在
kcpassword      2 处            ← 自动登录口令载体
dslocal         3 处
loginwindow     5 处
```

**这个 seed 就是 P0-07 时代建 Data 卷所用的种子：账户 `unixnu`，自动登录已开。开机不需要密码。**

### 2.5 两条链逐一核验

| 镜像 | 容器 | 内核 crc32 | 含 seed UUID | 含旧 UUID | 自洽 | 静默 |
|---|---|---|---|---|---|---|
| `P0-01-BootReset.img` | boot.img v4 | `0xaee4d8ad` | 1 处 | 0 处 | ✅ | ✅ 无 `-v`，`timeout=1` |
| **`P0-02-Normal.img`** | **boot.img v4** | `0xbb001468` | 1 处 | 0 处 | ✅ | ✅ 无 `-v`，`timeout=1` |
| **`P0-07-Auto3s`** | **vendor_boot** | `0xbb001468` | 1 处 | 0 处 | ✅ | ❌ 带 `-v`，`timeout=3` |
| `P0-05-v0.img` | boot.img **v0** | — | — | — | 未解（LZ4 压缩 ramdisk） | — |

**P0-02 与 P0-07 是同一个内核（crc32 `0xbb001468`）**，差异只在容器、菜单标题、`timeout`（1 vs 3）和那个 `-v`。

即 **P0-02 = P0-07 去掉 verbose 的 boot_a 版本，且同样已打 VROOT 补丁**。上一轮做的 `r33`–`r39` 在功能上只是它的劣化重复品。

- `P0-02` sha256 `517e927d609da1cc2b39a3a730d0c407b6fa3420a973d7a6e612b73f8726aaca`
- `P0-01` sha256 `99ea77f300deb43f19cc80f8ed8a0a773ad70bfd9d15e3b9187ba49415357fec`

### 2.6 P0-02 payload 完整性与签名自洽（离线核验）

```
payload 清单
  kernel.macho                  143,966,208 B
  kernel.macho.gpuaddon          16,836,176 B
  kernel.macho.trustcache           451,676 B    magic 04 00 00 00 14 00 00 00，约 9,409 条
  kernel.macho.adt                   18,564 B
  kernel.macho.vroot                  1,712 B
  kernel.macho.crypto-hmac.json         344 B
  scratch-data.img               21,897,360 B
EFI 根：unixnu.toml 1,210 B + Payloads/

签名核验（seal-source-crypto-kernel 产物）
  kernel_sha256      3fc148a16415d5952af89ded0f0680a0ccfa307bcd1d1ce0d6073d1ed4c2c349
  code_file_offset   0x4920000   code_bytes 13,250,144
  hmac_file_offset   0x370f58
  kernel sha256 匹配   True
  HMAC(code) 匹配      True
  → 签名完整，可引导
```

`kernel.macho.vroot` 是自定义二进制清单 `VROOTB01`：8 字节 magic + `version=1` + `entries=3` + `total=1712`，随后 3 个 `VROOT01` 条目各 544 B。条目里记的是**卷区段**（如 `0x35fe00000` 字节 / `0x35fe00` 个 4 KiB 块，`0xade00000` / `0xade00`，`0x3400000` / `0x3400`）加尾部散列，**不含文本或原始字节形式的卷 UUID** —— 所以 Data 卷的绑定关系只在内核里（见 2.1 的字节检索），这份清单管的是另一层。

### 2.7 WSL 构建区完好

```
/root/sheng/UniXNU      HEAD 77b6ba9  fix(tools): record live checked-out revision…
/root/sheng/device-hm   HEAD 25d8b33  perf(cpufreq,thermal): cap CPU mem_bcm to tier 1…
/root/sheng/p0-work/    seed39、r39-payload.img、vm.raw、v0?.*、kernel.macho 全在
```

`p0-pack.py` 依赖链完整（`r39-payload.img` → `seed39` → `runtime.seed_uuid` → 替换 `vm.raw` 旧 UUID → `patch-xnu-entry-probe.py` → `seal-source-crypto-kernel.py`），**"改 seed + 重打内核"已脚本化，随时可重跑**。

---

## 三、锁屏密码问题的根因（闭环）

```
make-macos-data-seed.py 造的 seed 带自己的 APFS Data 卷 UUID（本例 AC9C8DAD-…）
        ↓
XNU 里的 VROOT KEY 必须等于该 UUID，否则驱动拒绝挂载：
        offline scratch Data mount failed: 2
        ↓
上一轮镜像：内核 VROOT = 79157BD4-…（未打补丁），seed UUID = AC9C8DAD-…
        ↓
seed 挂不上
        ↓
data-persist=2 + native-ufs-root=1 生效 → 改用 UFS 上那份持久化 Data
        ↓
那里是 P0-07 时代建的账户 → 密码未知 → 锁屏输什么都不对
```

**因此下列尝试全部打在错的层**：`-s` 单用户、`-v` verbose、`data-persist=0`、`log-reserve=512`、更换 seed 内容。它们都没有触及"内核 VROOT ≠ seed UUID"。

**密码本身不重要**：`autoLoginUser = unixnu` 已在 seed 里设好，正常开机直达桌面。密码只在手动登录 window server 时才需要。

---

## 四、设备当前风险

| 项 | 状态 | 说明 |
|---|---|---|
| `vendor_boot` | 应为 P0-07 | 用户确认可进桌面、可正常重启 |
| `boot_a` | **未知** | `r37`–`r39` 都是 `boot.img`，若被 `fastboot flash boot_a` 写入，ABL 可能优先走它 → 复现锁屏 |
| 持久化 Data 窗口 | **低风险** | `log-reserve=512` 只改了"算地址"的输入；`r37`–`r39` 在挂载失败后应无写入。仍需实测确认桌面数据未变 |
| `fastboot boot` 的临时性 | 已确认 | 上一轮多次 `Load Error` 真因是设备拒绝态，冷启动（长按电源 15 s）可复位，不是内核尺寸限制 |

---

## 五、证据链缺口（本项目最该补的工程债）

**目前不存在任何设备侧运行时日志。** `p0-work/firmware-diag.log`（2,265,252 B）经核查是 EDK2 UEFI 的**编译**输出：

```
Build start time: 15:55:26, Dec.04 2026
Build end time:   06:05:05, Dec.14 2026
FVMAIN         [99%Full] 5,656,576 total, 5,652,816 used, 3,760 free
FVMAIN_COMPACT [34%Full] 3,145,728 total, 1,094,912 used, 2,050,816 free
```

两个后果：

1. **所有设备结论只能来自"用户看到的屏幕"** —— 这解释了上一轮为何在锁屏问题上反复试错：没有可读的 `dmesg`、没有串口、没有 SSH、没有屏幕抓取通道。
2. **`FVMAIN` 已 99% 满（只剩 3,760 B）** —— UEFI 固件卷几乎无余量，后续往 EFI 里加任何东西都会超，需先腾空间。

**补救建议**：让 `log=1` 的输出落到持久化 store（`sheng-log-reserve` 机制已存在），或做一次 `vc-text=1` 的完整启动录像，形成第一份可复盘的启动日志。

---

## 六、缺失产物（文档提到但磁盘上不存在）

```
boot_a-dualboot-huanmeng-16g-455g.img   缺失
sheng-huanmeng-16g-455g.img             缺失
boot_a-stock.img                        缺失   ← 原厂 boot_a 备份没留，回退安卓有风险
```

`FLASH_AND_RECOVERY.md` 里的命令是**设计稿**，没有执行记录；真实刷过哪个分区、用什么命令，没有落盘 —— 这是要补的第一条工程债。

**已有备份**：`work/vend40/vendor40.img`（96 MiB 原厂 vendor_boot）+ `work/vend40/backup.txt`（含 sha256 与扇区数），这条退路是通的。

---

## 七、恢复 runbook（设备进 fastboot 后执行）

### 第 0 步：先诊断，不写盘

```bash
fastboot getvar current-slot
fastboot getvar slot-successful:a
fastboot getvar slot-retry-count:a
fastboot getvar partition-size:boot_a
fastboot getvar partition-size:vendor_boot
fastboot getvar has-slot:vendor_boot
```

判读：若 `has-slot:vendor_boot` 为空或 `no`，说明该机型 `vendor_boot` 不是独立槽位分区，P0-07 那条链的落地方式需重新确认。

### 第 1 步：优先临时启动 P0-02（静默、已核验自洽）

```bash
fastboot boot sheng-27.3-P0-02-Normal.img
```

- boot.img v4，77,197,312 B
- 内核与 P0-07 相同，无 `-v`，`timeout=1` 静默快启

**判据**：约 1 秒自动引导 → 直接进桌面（不需密码、无刷屏文字）。

### 第 2 步：P0-02 不成立时改试 P0-07

```bash
fastboot boot P0-07-Auto3s-vendor_boot-BB001468.img
```

若 ABL 拒绝 `fastboot boot` 一个 vendor_boot 镜像，改 `fastboot flash vendor_boot` + `fastboot reboot`。**这条会写盘，先备份当前 vendor_boot。**

### 第 3 步：想拿回"已知密码"时（可选，会重建 Data）

1. macOS VM（已在运行，`ezhy` / `<LOCAL_PASSWORD>`）
2. 生成新 seed，**复用同一个 volume UUID**，这样内核 VROOT 不用改：

```bash
make-macos-data-seed.py <OS.dmg> /tmp/new.dbr \
  --gib 210 --user unixnu:sheng --auto-login --skip-setup \
  --volume-uuid AC9C8DAD-5A31-4CD4-9CBA-6C0345FA83A0
```

3. 替换 payload 里的 `scratch-data.img`，按 `p06.py` / `p07.py` 的方式重打 vendor_boot
4. 开机菜单选 **`Initialize macOS Data and boot`**（`data-reset=1`）→ Data 由新 seed 重建，账户 `unixnu` / 密码 <LOCAL_PASSWORD>

走的是项目自己设计的机制。代价是 macOS 侧已装软件被清空。

---

## 八、下一阶段真正该做的

| 优先级 | 事项 | 现状 | 需要的证据 |
|---|---|---|---|
| 1 | **恢复可引导状态** | 未知 | 进桌面截图 |
| 2 | Wi-Fi 吞吐慢 | 已定性为"慢"，无对照 | 同热点下平板 vs 手机的速率数字 |
| 3 | 充电与发热 | 已有两轮 `ShengBattery` 位域判读 | 满电过程记录（停充电量、充电上限、空闲负载） |
| 4 | 键盘键位映射 | 能输入，映射未知 | 逐键测试表 |
| 5 | 补原厂 `boot_a` 备份 | **缺失** | `fastboot dump` 或线刷包提取 |
| 6 | 把 P0-07 改成静默版 | 已在 P0-02 上达成 | 直接改用 P0-02 |
| 7 | 建第一条设备运行时日志 | **不存在** | `log=1` 落盘 或 `vc-text=1` 录像 |

---

## 九、文件索引

**可引导基线**

- `work/sheng-27.3-P0-02-Normal.img` — boot.img v4，静默，已核验自洽（首选）
- `work/P0-07-Auto3s-vendor_boot-BB001468.img` — vendor_boot，verbose，用户已确认可用
- `work/P0-01-BootReset.img` — boot.img v4，静默，内核 crc 不同（含 BootReset 补丁）
- `work/vend40/vendor40.img` — 原厂 vendor_boot 备份（退路）

**打包脚本（按执行顺序）**

- `work/p0-pack.py` — boot.img 链：seed UUID → 内核 VROOT → 加签 → 合成
- `work/p06.py` / `work/p07.py` — vendor_boot 链：改 toml、重编 ramdisk
- `work/verify06.py` — 校验 vendor_boot 布局字段一致

**文档**

- `work/mi6spro/README.md` — 8 个坑与对应补丁（16 GB 内存、root manifest、SEP 12 分钟、音频、重启进 fastboot、段溢出、ARMv8 crypto、温控）
- `work/P1/README.md` — P1 驱动验收记录与实机更新
- `work/mi6spro/docs/FLASH_AND_RECOVERY.md` — 刷机设计稿（命令未执行过，产物缺失）

**WSL 构建区**

- `/root/sheng/p0-work/` — 全部中间产物
- `/root/sheng/UniXNU` @ `77b6ba9`，`/root/sheng/device-hm` @ `25d8b33`

**本次新增的核验脚本**

- `verify_p007.py` — 单镜像深度核验（vendor_boot）
- `verify_any.py` — 两种容器通用核验（boot.img v4 + vendor_boot）
- `pad_diag.ps1` — 设备只读诊断 + P0-02/P0-07 启动
