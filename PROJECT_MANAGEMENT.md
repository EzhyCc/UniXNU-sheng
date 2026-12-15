# Tablet macOS Project Management

This branch (`project-management`) is a project overlay on top of the `EzhyCc/UniXNU-sheng` source tree. It keeps the source for reference while adding the tablet macOS project record, open tasks and WorkBuddy bootstrap for the on-device agent.

## Current device state (2026-12-16)

- Device: Xiaomi Pad 6S Pro (`sheng`, SM8550, serial `d48878fe`), 16 GB RAM, 1 TB UFS.
- Current working system: macOS 27.3 Beta (26C5035r), memory ~14.96 GB, Data total 488.55 GB (455 GiB).
- Current boot image: `boot_a-kShimC-android-macos-fastmenu.img` (SHA256 `7e68cac62f4488e0b5a7f7dcaec7360d0f16579af4b403bbf4b6181d3cb80a59`).
- `vendor_boot_a` is the stock OS4 backup; Android `userdata` and the old owner-signed root are preserved.
- GPU stack is loaded: `AGXAccelerator`, `NativeAdrenoMetal`, WindowServer has `AGXDeviceUserClient`.
- SSH: `unixnu@<TABLET_LAN_IP>` (password as in the project record).
- **PR #183 hybrid image is built but not yet able to enter macOS; first test ended at the UniXNU menu. The device was rolled back to the fastmenu image.**

## Immediate open tasks

0. P0 Safari/WindowServer CoreAnimation recursion freeze (opened `xfltd.org`; WindowServer 91.3% CPU; sample stack loops in `CA::OGL::render_layers` / `ImagingNode::render` / `LayerNode::apply`; killing Safari returns WindowServer to 0.7%). See `docs/CURRENT_ISSUES_20261216.md`; WorkBuddy to research upstream and Apple-side boundary, DSH to execute.
1. WorkBuddy: read the tablet by itself and collect CPU/GPU/WindowServer and UI latency baselines.
2. Diagnose the PR #183 hybrid boot loop (screen/panic log needed) and preserve a rollback path.
3. Full PR #183 merge: align the required upstream `UniXNU` core/ArmCpu/Ath12kWifi/ShengUfs companion versions without losing P1 16GB/14G/455G/old-root support.
4. kShimC outer menu startup time (>20 s) optimization.
5. Validate normal restart, Android outer-menu boot, and 1 s inner menu after the kernel work settles.

## WorkBuddy on the tablet

WorkBuddy should clone this branch, read `docs/TASKS.md`, `docs/PR183_HANDOFF.md`, `work/P1/1tb/PROGRESS.md`, and run `workbuddy/collect-tablet-state.sh` on the tablet. See `workbuddy/README.md` for the read-only collection procedure.

## Artifacts

Large images and kernels are intentionally not committed. Hashes and build records are in `docs/PR183_HANDOFF.md` and `work/P1/1tb/PROGRESS.md`.

- Working kShimC image: `C:\SGL\kshimc-build\boot_a-kShimC-android-macos-fastmenu.img` — SHA256 `7e68cac62f4488e0b5a7f7dcaec7360d0f16579af4b403bbf4b6181d3cb80a59`.
- Hybrid image (untested boot, failed first boot before rollback): `C:\SGL\kshimc-build\boot_a-kShimC-android-macos-pr183-hybrid.img` — SHA256 `ff929286a0f41f7ad276c62c73598620c8d968e123c3b437df1b9af41ea6b3c0`.
- Kernel source/build worktrees: `/Users/ezhy/pr183/device-hm` (PR head `48e6ba4`), `/Users/ezhy/pr183/p1merge` (P1 base + PR merge).

## Notes

- Do not overwrite the current working root, `userdata` or `boot_b`.
- `gpu-bundle-system` stays off on macOS 27.3; upstream records show it can make WindowServer lose the Metal device.
- Hybrid is not a full PR #183 build: see `docs/PR183_HANDOFF.md` for retained P1 files, compatibility stubs and blockers.
