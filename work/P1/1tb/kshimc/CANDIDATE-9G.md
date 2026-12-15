# kShimC candidate: default 9 GiB memory ADT (2026-12-15)

## Why

The failed kShimC attempt showed the outer kShimC menu and the inner UniXNU
menu (Boot / Initialize macOS Data and boot), but selecting either entry
returned to Fastboot.

The P1 1TB payload inherited the candidate14 ADT, whose memory window is the
P1-specific 14 GiB window:

- P1 ADT: `darwinboot-memory-size = 0x380000000` (14 GiB), floor
  `0x880000000`.
- Group/staging ADT (huanmeng default used with kShimC): memory-size
  `0x240000000` (9 GiB), floor `0x8C0000000`, same outside-memory settings.
- The two ADTs otherwise differ only in `random-seed` and
  `product-soc-name`; unique-chip-id is the same.

The kShimC/huanmeng route expects the 9 GiB default window (with the UEFI
high-bank path), while the P1 14 GiB managed window was built for the P1
direct-boot chain. The candidate below swaps only the ADT memory window on
the existing P1 1TB kernel/root image; it does not rebuild XNU/UEFI.

## What was built

- `p1-9g.adt`: P1 ADT with the three memory properties copied from the
  group/default ADT (`size`, `floor`, `outside-kept`); all other P1
  properties including `product-soc-name` and `random-seed` retained.
  SHA256 `b22763dc991a97654f58962e9c5b2d660586d05165272b5f1793ce5f1756fdbb`.
- `new-9g.rd`: P1 `new.fat` with the ADT replaced and UNXNFAT1 re-encoded;
  85,399,608 B, SHA256 `efc8b33ed4abb48ba806889c15b03928a00120e8ce6b77cae8aeb34d69bc488c`.
- `single-macos-9g.img`: same P1 highbank UEFI loader/DTB + new ramdisk;
  86,593,536 B, SHA256 `09d0c773916cb42faa0857eafc0bda02b2c0df73454963f8c7b6ae07553cdd5f`.
- `boot_a-kShimC-android-macos-9g.img`: 141,176,832 B,
  SHA256 `fddecc24b054b42afe53b36cef4d3113874405443747df369a53d5df2ae2c507`,
  under the 176 MiB limit. Same stock HyperOS 4 Android kernel, UEFI,
  DTB, runtime and 455G seed; ADT memory changed only.

## Test result (2026-12-15 13:40)

The 9 GiB ADT candidate was flashed to `boot_a` and rebooted. It still
returned to Fastboot; the 9 GiB/14 GiB ADT change alone did not fix the
failure. The next isolation test is the P1 direct chain (boot-loader-v4 +
vendor_boot-1tb-455g) in slot a, with userdata untouched.

## Not yet tested (historical)

Test sequence:
1. `fastboot flash boot_a boot_a-kShimC-android-macos-9g.img`
2. Reboot; select macOS in the kShimC menu, then `Initialize macOS Data and
   boot` in the inner UniXNU menu.
3. If it returns Fastboot, restore stock `boot_a`; the Android userdata
   remains untouched.

The next fallback is to rebuild the sheng-uefi/kernel from a clean huanmeng
source with the mi6spro 16 GiB patch, rather than reusing the P1 UEFI binary.
