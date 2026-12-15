# EZHY-004 温控/充电真机只读测量清单

所有命令均为**只读诊断**，不写入任何分区、不修改系统设置、不刷机。
执行前请确认设备当前状态（注意 `work/P1/1tb/PROGRESS.md` 记录的 1TB 安装中途状态）。
输出请原样保存（截图或文本），标注执行时间与场景。

## 场景 A：空闲基线（开机进桌面后静置 10 分钟）

```sh
# 电源与电池
pmset -g batt
pmset -g ps
pmset -g therm
ioreg -rn AppleSmartBattery | grep -E "Temperature|InstantAmperage|Amperage|Voltage|CurrentCapacity|MaxCapacity|ExternalConnected|FullyCharged|IsCharging|CycleCount"

# 热与电源模式
sysctl -n kern.unixnu_power_mode
sysctl -a | grep -iE "thermal|temperature|power_mode|charge"

# 芯片特性（验证假设 H1：硬件加密是否暴露）
sysctl -n hw.optional.arm.FEAT_AES hw.optional.arm.FEAT_PMULL hw.optional.arm.FEAT_SHA1 hw.optional.arm.FEAT_SHA256 2>/dev/null
```

## 场景 B：持续负载（约 15 分钟）

负载来源任选其一并记录：视频播放 / 远程编码 / 本机编译任务。
期间每 5 分钟记录一次：

```sh
pmset -g therm
ioreg -rn AppleSmartBattery | grep -E "Temperature|Amperage|ExternalConnected|IsCharging"
sysctl -n kern.unixnu_power_mode
```

另做一次软件加解密吞吐对照（验证 H1）：

```sh
openssl speed -evp aes-128-cbc 2>&1 | tail -5
```

## 场景 C：充电行为

从当前电量开始接入原装充电器，记录：

- 起始电量、每 10 分钟电量与 `Amperage`（电流）
- 边充边用（场景 B 负载）时的温度与电流
- 达到 100% 所需时间；是否出现"到不了 100% / 提前停充"

## 场景 D：重启后保持

正常重启（**仅在用户确认可重启时执行**，注意 1TB 状态）后确认：

```sh
sysctl -n hw.memsize          # 应为 16,344,924,160（15.22 GiB 基线保持）
sysctl -n kern.unixnu_power_mode
pmset -g batt
```

## 记录要求（AGENTS.md 第十三/十七章）

每条数据标注：执行时间、场景、命令、原始输出。
严格区分"单次观察"与"回归通过"；本清单全部通过后也只是**真机验证**，
长期稳定性需连续多日记录后才能升级结论。

## 安全限流（先测后调）

`sheng_charge_limit_pct`、thermal trip 点等参数在基线测量完成前**不得修改**。
若测量显示过热或充电异常，优先记录现场，回退方案保留当前已验证的 P0-07/candidate14-high 链。
