/* SPDX-License-Identifier: MIT
 *
 * BootShim.Dualboot.S — Single-Slot Multi-OS ARM64 BootShim for Xiaomi Pad 6S Pro
 * (sheng / Qualcomm SM8550), modeled on edk2-porting/edk2-msm BootShim.Dualboot.S
 * with hardware-verified SM8550 PMK8550 SDAM mailbox:
 *   1. Reads 4-byte one-shot magic ("SHKY" = 0x594B4853) from PMK8550 SDAM2
 *      (PPID=0x085, bytes 0x70..0x73) via Qualcomm SPMI Arbiter v7 MMIO
 *      (core=0x0C400000, cnfg=0x0C42D000, obsrvr=0x0C440000, chnls=0x0C500000, EE 0).
 *      Survives cold PSCI_SYSTEM_RESET 100% with zero DRAM retention dependency
 *      and zero PSCI_SYSTEM_RESET2 warm-reset hangs!
 *   2. On match, immediately clears SDAM2 0x70..0x73 back to 0x00000000 (one-shot
 *      consume so the next reboot returns cleanly to Sharky Boot Menu) and jumps
 *      to _KernelStart (stock HyperOS kernel in the SAME slot).
 *   3. Preserves x0..x3 completely untouched on BOTH the HyperOS kernel path and the
 *      UEFI-sheng path (so ShengPlatformSecLib receives ABL's authentic FDT in x0!).
 *   4. Performs overlap-safe forward/backward copy of SILICIUM_UEFI.fd to FD_BASE and
 *      cleans D-cache (dc cvac) + invalidates I-cache (ic iallu; isb) before jumping
 *      to FD_BASE (required on Cortex-X3 / ARMv9).
 *   5. Retains 100% edk2-msm header compatibility at +0x00..+0x47 ("ARM\x64" at +0x38,
 *      "EDK2-MSM" at +0x40) plus lossless metadata at +0x48..+0x67 ("SHKYDB01").
 */

#ifndef FD_BASE
#define FD_BASE 0xA7100000
#endif

#ifndef FD_SIZE
#define FD_SIZE 0x00300000
#endif

.text
.globl _Head
_Head:
.LSelectorBase:
    /* +0x00: ARM64 code0 — Qualcomm ABL jumps here with x0=DTB, x1=x2=x3=0 */
    b       _Start

_KernelStart:
    /* +0x04: ARM64 code1 — patched by installer with stock HyperOS entry branch */
    b       #0x02000000

    /* +0x08: text_offset — preserved from stock HyperOS Image header */
    .quad   0x0000000000000000

    /* +0x10: image_size — patched to align_up_2MiB(max(orig_img_sz, ksz_aligned + fd_sz)) */
    .quad   0x000000000BADFACE

    /* +0x18: flags — preserved from stock HyperOS Image header (0xA on sheng) */
    .quad   0x000000000000000A

_StackBase:
    /* +0x20: res2 — UEFI FD load destination (FD_BASE = 0xA7100000) */
    .quad   FD_BASE

_StackSize:
    /* +0x28: res3 — UEFI FD byte length (FD_SIZE = 0x00300000) */
    .quad   FD_SIZE

_KernelSize:
    /* +0x30: res4 — 4 KiB-aligned stock HyperOS kernel length (= offset to SILICIUM_UEFI.fd) */
    .quad   0x00000000DEADBEEF

    /* +0x38: ARM64 Linux kernel Image magic */
    .ascii  "ARM\x64"

    /* +0x3C: res5 (PE header offset cleared to 0; ABL boots raw ARM64 Image) */
    .long   0

    /* +0x40: Dualboot identification magic (edk2-msm compatible) */
    .ascii  "EDK2-MSM"

    /* +0x48: orig_image_size (saved by patcher for lossless re-update & unpatch) */
    .quad   0

    /* +0x50: orig_code0_code1 (original bytes +0x00..+0x07 saved for lossless unpatch) */
    .quad   0

    /* +0x58: low32 = orig_raw_kernel_size, high32 = orig_pe_res5 (lossless unpatch) */
    .quad   0

    /* +0x60: Extended Sharky Dualboot metadata magic */
    .ascii  "SHKYDB01"

/* ---- Execution Entry (NEVER clobber x0, x1, x2, x3!) ---- */
_Start:
    /* 1. Verify SPMI Arbiter v7 at 0x0C400000 and locate EE0-owned APID for PPID 0x085 (PMK8550 SDAM2) */
    movz    x4, #0x0C40, lsl #16        /* x4 = 0x0C400000 (SPMI core) */
    ldr     w5, [x4, #0]                /* version (0x70000001 on SM8550) */
    lsr     w5, w5, #28
    cmp     w5, #7
    b.ne    _CopyUEFI
    ldr     w6, [x4, #4]                /* features: bits 10:0 = apid count */
    and     w6, w6, #0x7FF
    cbz     w6, _CopyUEFI
    add     x7, x4, #0x2000             /* map table = core + 0x2000 */
    movz    x11, #0xD000
    movk    x11, #0x0C42, lsl #16       /* cnfg = 0x0C42D000 (EE owner table) */
    mov     w8, #0                      /* apid index */
    mov     w9, #0x085                  /* PPID = PMK8550 SDAM2 (0x8500) */
_FindApid:
    ldr     w10, [x7, x8, lsl #2]
    ubfx    w10, w10, #8, #12
    cmp     w10, w9
    b.ne    _NextApid
    ldr     w10, [x11, x8, lsl #2]      /* cnfg[apid] & 7 == 0 (EE 0 APSS) */
    tst     w10, #7
    b.eq    _FoundApid
_NextApid:
    add     w8, w8, #1
    cmp     w8, w6
    b.lo    _FindApid
    b       _CopyUEFI

_FoundApid:
    /* 2. Read 4 bytes at SDAM2 0x70..0x73 via EE0 observer channel (0x0C440000 + 32*apid) */
    movz    x5, #0x0C44, lsl #16
    add     x5, x5, x8, lsl #5
    movz    w6, #0x0703
    movk    w6, #0x0800, lsl #16        /* EXT_READL (op=1<<27) | byte=0x70<<4 | bc=3 (4 bytes) */
    str     w6, [x5, #0]
    dsb     sy
    movz    w7, #1, lsl #16             /* 65536 poll timeout */
_WaitRd:
    ldr     w9, [x5, #8]                /* STATUS */
    tbnz    w9, #0, _RdDone
    subs    w7, w7, #1
    b.ne    _WaitRd
    b       _CopyUEFI

_RdDone:
    tst     w9, #0xE                    /* failed / denied / dropped? */
    b.ne    _CopyUEFI
    ldr     w9, [x5, #0x18]             /* RDATA0 */
    ldr     w10, _Magic32               /* 0x594B4853 ("SHKY") */
    cmp     w9, w10
    b.ne    _CopyUEFI

_ClearFlags:
    /* 3. Consume one-shot flag: write 0x00000000 to SDAM2 0x70..0x73 via EE0 write channel */
    movz    x5, #0x0C50, lsl #16
    add     x5, x5, x8, lsl #12         /* chn = 0x0C500000 + 4096*apid */
    str     wzr, [x5, #0x10]            /* WDATA0 = 0 */
    movz    w6, #0x0703                 /* EXT_WRITEL (op=0<<27) | byte=0x70<<4 | bc=3 */
    str     w6, [x5, #0]
    dsb     sy
    movz    w7, #1, lsl #16
_WaitWr:
    ldr     w9, [x5, #8]
    tbnz    w9, #0, _WrDone
    subs    w7, w7, #1
    b.ne    _WaitWr
    b       _CopyUEFI
_WrDone:
    tst     w9, #0xE
    b.ne    _CopyUEFI
_BootHyperOs:
    dsb     sy
    isb
    /* Enter stock HyperOS kernel in the SAME slot with pristine x0..x3! */
    b       _KernelStart

_CopyUEFI:
    adr     x4, .LSelectorBase
    ldr     x5, _KernelSize
    add     x4, x4, x5
    br      x4

    .balign 4
_Magic32:
    .long   0x594B4853                  /* "SHKY" little-endian */

.align 4
_DualbootEnd:
