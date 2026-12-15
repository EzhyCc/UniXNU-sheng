# WorkBuddy on the tablet

The tablet agent should read itself rather than depend on another machine's SSH session.

## Start

```bash
git clone https://github.com/EzhyCc/UniXNU-sheng.git
cd UniXNU-sheng
git checkout project-management
```

Read, in order:

1. `PROJECT_MANAGEMENT.md`
2. `docs/TASKS.md`
3. `docs/PR183_HANDOFF.md`
4. `work/P1/1tb/PROGRESS.md`
5. `PROJECT_MANAGEMENT.md` for device state and open tasks

## Read-only state collection

```bash
chmod +x workbuddy/collect-tablet-state.sh
./workbuddy/collect-tablet-state.sh
```

The script writes a timestamped directory on the desktop and does not write to the boot/root/Data volumes. It collects OS/kernel, memory, storage, GPU/Metal/WindowServer, power and recent relevant logs. It uses no `sudo`.

## First useful job

Open System Settings and reproduce the perceived rendering lag while collecting another state sample. Compare CPU/GPU usage, WindowServer clients and `NativeAdrenoMetal` presence. Record whether `gpu-bundle-system` is absent and whether any PR #183 options are actually enabled.

## Boundaries

- Do not run `fastboot`, partition tools or disk-formatting commands from WorkBuddy without the user's explicit instruction.
- Do not select Initialize in the UniXNU menu.
- Keep the working fastmenu boot image and old root intact as rollback.

## Current issues to research

See `ISSUES_RESEARCH.md` for the Safari/WindowServer CoreAnimation freeze and PR #183 merge blockers.
