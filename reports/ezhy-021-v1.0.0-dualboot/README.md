# EZHY-021: official v1.0.0 dual-boot adaptation notes

This report documents a **device-specific local adaptation** of the official [UniXNU-sheng v1.0.0](https://github.com/UniXNU/UniXNU-sheng/releases/tag/v1.0.0) build for the Xiaomi Pad 6S Pro (`sheng`, 16 GB RAM / 1 TB storage) and macOS 27.3 (`26C5035r`). It is not the mi6spro v14 image and does not include a boot image, Data seed, firmware, keys, or device identifiers.

## Pinned source baseline

| Component | Commit |
| --- | --- |
| UniXNU-sheng v1.0.0 | `57c106525f340cb869d4f6f98501bc7a1fcbc054` |
| UniXNU | `24d4779e28a6536f18d42bdcb1ea5ce8f5a09009` |
| uefi-sheng | `f8cd5789f33614fabee0901fbb512b050efbaa58` |
| UniXNU-sm8550-common | `507be685956d29a7e0f256f44547b732618c5375` |
| ShengUfs submodule at the device tag | `d9cdb02ce0f9a601224612cbbc791dc71c101801` |

The local build used the official v1.0.0 kernel and payload as its base. The official package workflow can resolve some dependencies at run time; a historical build is reproducible only when those resolved commits and local inputs are also pinned.

## Dual-boot change

On this device's existing dual-boot layout, the macOS root partition is named `macos`. The official ShengUfs v1.0.0 `RootLayout.h` searches for `userdata`. Apply `rootlayout-macos.patch` **inside the ShengUfs source checkout pinned above**, before building the kernel:

```sh
git -C drivers/ShengUfs rev-parse HEAD
git -C drivers/ShengUfs apply --check ../../reports/ezhy-021-v1.0.0-dualboot/rootlayout-macos.patch
git -C drivers/ShengUfs apply ../../reports/ezhy-021-v1.0.0-dualboot/rootlayout-macos.patch
```

The patch changes only the expected GPT partition name from `userdata` to `macos`. Do not apply it to a layout where the macOS root still uses `userdata`. The supplied `unixnu-dualboot.toml` is the menu template used for this local layout: macOS, `native-hyperos`, restart, and power off. It retains the official v1.0.0 macOS kernel arguments. The HyperOS menu path has **not** been independently device-tested.

## Local build inputs and boundaries

The official v1.0.0 package was built with the macOS 27.3 profile, 16K pages, all RAM, and the native GPU backend. The project-specific command used the same options as:

```sh
scripts/package.sh --os macos --page-size 16k --ram all --gpu-backend native --unixnu ../UniXNU --uefi ../uefi-sheng --data-ramdisk <local-scratch-data.img>
```

The local dual-boot assembly additionally required the owner's existing Android stock boot image, NativeSelector, UEFI firmware, verified dual-boot scaffold, Data seed and volume UUID, and platform chip ID. These inputs are **not included or derivable from this report**. The local assembly script contains owner-specific values and is intentionally not published. Use a separate output directory and verify all inputs against the target device before attempting any image assembly. The build command above alone does not reproduce the personalized image byte-for-byte.

## Verification scope

The first local candidate omitted the partition-name patch and stopped at ShengUfs root manifest selection. After the patch, the rebuilt local candidate passed offline unpacking checks and, in an authorized device test on 2026-12-27, booted macOS 27.3 and mounted the existing Data volume. This establishes the macOS boot and Data-mount result for that device only. The `native-hyperos` menu path, routine reboot between systems, GPU acceleration, and long-term stability remain unverified. Compilation and offline packaging are not substitutes for those device checks.

Retain the upstream authors' copyright and licenses. This report contains only the partition-name patch, menu template, and source/build notes. It does not publish the personalized boot image or proprietary inputs.
