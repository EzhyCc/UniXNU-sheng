#!/usr/bin/env python3
"""Apply the selected local XNU series in a disposable clone and report conflicts."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
if len(sys.argv) != 3 or sys.argv[2] not in ("baseline", "candidate"):
    raise SystemExit(f"usage: {sys.argv[0]} WORKTREE baseline|candidate")
WORKTREE = Path(sys.argv[1]).resolve()
MODE = sys.argv[2]
BASE_SOURCE = Path("/root/sheng/UniXNU/out/feeds/xnu-3199e8bc")
BASE_REVISION = "ac9718fb1af618d5ce8678d0dc6e8a58f252216f"
NEW_PATCH = "macos-perf-strip-dev-overhead.patch"
SOC_SERIES = Path("/root/sheng/UniXNU/out/feeds/UniXNU-sm8550-common-d37b04b3/patches/xnu-12377/series")
SERIES = [
    (WORKTREE / "profiles/arch/arm64e/patches/xnu/series", WORKTREE / "profiles/arch/arm64e"),
    (SOC_SERIES, SOC_SERIES.parent),
    (WORKTREE / "profiles/os/macos-27.3-26C5035r/patches/xnu/series", WORKTREE / "profiles/os/macos-27.3-26C5035r"),
    (Path("/root/sheng/device-hm/patches/xnu-12377/series"), Path("/root/sheng/device-hm/patches/xnu-12377")),
]
PREFIXES = {
    "arch": WORKTREE / "profiles/arch/arm64e",
    "soc": SOC_SERIES.parent,
    "os": WORKTREE / "profiles/os/macos-27.3-26C5035r",
    "device": Path("/root/sheng/device-hm"),
}
log_path = HERE / f"xnu-series-{MODE}.log"
work = Path(tempfile.mkdtemp(prefix=f"dsh-ezhy001-{MODE}-"))
lines = [f"mode={MODE}", f"work={work}", f"base={BASE_REVISION}"]

def run(args, *, cwd=None):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True)

try:
    for args in (
        ["git", "clone", "--quiet", "--shared", "--no-checkout", str(BASE_SOURCE), str(work)],
        ["git", "-C", str(work), "checkout", "--quiet", "--detach", BASE_REVISION],
    ):
        result = run(args)
        if result.returncode:
            lines.append(f"SETUP_FAILED {' '.join(args)}: {result.stderr.strip()}")
            raise SystemExit(1)

    total = applied = skipped = 0
    failed = []
    for series, base in SERIES:
        for number, raw in enumerate(series.read_text().splitlines(), 1):
            entry = raw.strip()
            if not entry or entry.startswith("#"):
                continue
            total += 1
            prefix, sep, rest = entry.partition(":")
            if sep and prefix in PREFIXES:
                path = PREFIXES[prefix] / rest
            else:
                path = series.parent / entry
            path = path.resolve()
            if not path.is_file():
                failed.append((str(series), number, entry, "MISSING"))
                continue
            if MODE == "baseline" and path.name == NEW_PATCH:
                skipped += 1
                lines.append(f"SKIP {path.name}")
                continue
            check = run(["git", "-C", str(work), "apply", "--check", str(path)])
            if check.returncode:
                failed.append((str(series), number, entry, check.stderr.strip()))
                lines.append(f"FAIL {path.name}: {check.stderr.strip()}")
                break
            applied_result = run(["git", "-C", str(work), "apply", str(path)])
            if applied_result.returncode:
                failed.append((str(series), number, entry, applied_result.stderr.strip()))
                lines.append(f"FAIL_APPLY {path.name}: {applied_result.stderr.strip()}")
                break
            applied += 1
            lines.append(f"PASS {path.name}")
        if failed:
            break

    lines.append(f"SUMMARY mode={MODE} entries={total} applied={applied} skipped={skipped} failed={len(failed)}")
    if failed:
        lines.append("FAILED_SERIES=%s:%s" % (failed[0][0], failed[0][1]))
        lines.append("FAILED_ENTRY=" + failed[0][2])
        lines.append("FAILED_REASON=" + failed[0][3])
        raise SystemExit(1)

    if MODE == "candidate":
        config = (work / "config/MASTER.arm64.bcm2837").read_text()
        zalloc = (work / "osfmk/kern/zalloc.c").read_text()
        required = {
            "IOKIT_DEV": "#  IOKIT_DEV =      [ IOKIT_BASE ]",
            "LIBKERN_DEV": "#  LIBKERN_DEV =    [ LIBKERN_BASE ]",
            "PERF_DBG_DEV": "#  PERF_DBG_DEV =   [ PERF_DBG_BASE config_dtrace zleaks alternate_debugger sched_hygiene_debug config_debug_syscall_rejection PERF_EXTRAS_DEV ]",
            "MACH_DEV": "#  MACH_DEV =       [ MACH_BASE config_skip_precise_user_kernel_time config_io_accounting config_task_suspend_stats ]",
            "VM_DEV": "#  VM_DEV =         [ VM_BASE dynamic_codesigning VM_EXTRA_DEV ]",
        }
        for name, wanted in required.items():
            if wanted not in config:
                lines.append(f"CONTENT_FAIL {name}: expected {wanted!r}")
                raise SystemExit(1)
        if "#if IOTRACKING" not in zalloc:
            lines.append("CONTENT_FAIL zalloc.c: IOTRACKING guard missing")
            raise SystemExit(1)
        lines.append("CONTENT_PASS config/zalloc checks")

        profile = WORKTREE / "profiles/os/macos-27.3-26C5035r"
        if 'CONFIG_XNU_UBSAN_MINIMAL_RUNTIME="DEBUG"' not in (profile / "configs/macos.config").read_text():
            lines.append("CONFIG_FAIL macos.config UBSAN option missing")
            raise SystemExit(1)
        if "../xnu-12377/macos-perf-strip-dev-overhead.patch" not in (profile / "patches/xnu/series").read_text():
            lines.append("CONFIG_FAIL series entry missing")
            raise SystemExit(1)
        import hashlib
        patch_hash = hashlib.sha256((profile / "patches/xnu-12377/macos-perf-strip-dev-overhead.patch").read_bytes()).hexdigest()
        if patch_hash != "23bb88b21a5e72338eba4ac325cce1d02af3c2ff372d80ebd37af73679e66942":
            lines.append("CONFIG_FAIL new patch hash " + patch_hash)
            raise SystemExit(1)
        shell_check = run(["bash", "-n", str(WORKTREE / "scripts/build-xnu-4k-baseline.sh")])
        if shell_check.returncode:
            lines.append("SHELL_FAIL " + shell_check.stderr.strip())
            raise SystemExit(1)
        lines.append("SHELL_PASS build-xnu-4k-baseline.sh")
    lines.append(f"RESULT={MODE}: PASS")
    print(f"{MODE}: PASS ({applied} patches applied)")
finally:
    log_path.write_text("\n".join(lines) + "\n")
    shutil.rmtree(work, ignore_errors=True)
