# EZHY-011 最终源码补丁

这些补丁是从 2026-12-22 实际构建成功的 WSL overlay 树导出的完整差异，不是从旧脚本推演出来的。应用前请核对基线提交。

## 基线

| 仓库 | 基线提交 | 说明 |
| --- | --- | --- |
| `UniXNU` | `733ec93c4b6e41e9b08eef71c7062a9f4758418f` | 设备构建树的 core 仓库 |
| `uefi-sheng` | `f8cd5789f33614fabee0901fbb512b050efbaa58` | 设备构建树的 UEFI 仓库 |
| `UniXNU-sheng` | `358df514adf25918951b6391954964776d215315` | 本次最终链使用的设备仓库（这些补丁不修改它） |

## 补丁列表

| 文件 | 适用基线 | 目标 |
| --- | --- | --- |
| `UniXNU-bf25-native-os4.patch` | `UniXNU 733ec93…` | 已验证单镜像的卡片 UI + `native-hyperos` 动作 + `NativeHyperOs.h` + Android 原生 initrd 路径（8 个文件） |
| `UniXNU-macos-first.patch` | `UniXNU 733ec93…` | 在上一方案基础上改为 macOS 优先、默认 xnu、15 秒（同上文件，内容不同） |
| `UniXNU-cherry-blossom.patch` | `UniXNU 733ec93…` | 在 `macos-first` 基础上增加樱花背景头文件（10 个文件） |
| `uefi-sheng-memorymap.patch` | `uefi-sheng f8cd578…` | 让 UEFI 内存图同时保留 ABL initrd 与内嵌 FAT 范围（`Inputs[3]`/`InputCount`）；与任一 UniXNU 补丁一起使用 |

**不要叠加两个 `UniXNU-*` 补丁**：它们是同一基线上的三个替代版本。先选一个（验证基线用 `bf25-native-os4`），再应用 `uefi-sheng-memorymap.patch`。

## 应用方法

```bash
# 在 EZHY-010 构建树根目录，例如 /root/sheng/ezhy-010
patch_root=/path/to/work/P1/ezhy-011/repro/patches

git -C UniXNU apply --check "$patch_root/UniXNU-bf25-native-os4.patch"
git -C UniXNU apply         "$patch_root/UniXNU-bf25-native-os4.patch"
git -C uefi-sheng apply --check "$patch_root/uefi-sheng-memorymap.patch"
git -C uefi-sheng apply         "$patch_root/uefi-sheng-memorymap.patch"
```

补丁中的 `package/.../Boot.c` 保留了一段 Android 原生 initrd 处理（来自日期更早的 cards/abl 阶段），最终 `native-hyperos` 动作并不依赖它，但它在已验证源码快照里，故一并保留。只移植 `native-hyperos` 时，可只取 `Internal.h`、`Config.c`、`Boot.c` 的 `NativeHyperOs` 相关改动和 `NativeHyperOs.h`。

## 校验

本归档提交前已对上述四个补丁执行 `git apply --check`，全部通过；详见 [`REPRODUCE.md`](../../REPRODUCE.md) 的“本轮复核记录”。
