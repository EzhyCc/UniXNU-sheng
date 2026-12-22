/*
 * EZHY-011 HyperOS reset helper (EFI application).
 *
 * Follows the single-slot dualboot protocol used by SharkyWoA/UEFI-sheng:
 * write the one-shot SHKY magic to PMK8550 SDAM2 through SPMI Arbiter v7,
 * clear the stale reboot reason / SDI state, then issue a cold reset.
 * The persistent BootShim.Dualboot in boot_a consumes the magic on the next
 * boot and jumps to the stock HyperOS kernel with ABL's x0..x3 intact.
 */
#include <Uefi.h>

#define SHKY_MAGIC             0x594B4853ULL  /* "SHKY" LE */
#define SDAM0_PPID             0x071U
#define SDAM2_PPID             0x085U
#define SDAM0_REBOOT_CELL      0x48U
#define SDAM0_REBOOT_MASK      0xFEU
#define SDAM2_MAGIC_CELL       0x70U

#define SPMI_CORE_ADDR         0x0C400000ULL
#define SPMI_CNFG_ADDR         0x0C42D000ULL
#define SPMI_OBS_ADDR          0x0C440000ULL
#define SPMI_CHN_ADDR          0x0C500000ULL
#define SPMI_POLLS             100000U

STATIC UINT64
EFIAPI
ShengSmcCall4 (
  IN  UINT64  Fid,
  IN  UINT64  Arg1,
  IN  UINT64  Arg2,
  IN  UINT64  Arg3,
  OUT UINT64 *OutR1 OPTIONAL
  )
{
  register UINT64 X0 __asm__ ("x0") = Fid;
  register UINT64 X1 __asm__ ("x1") = Arg1;
  register UINT64 X2 __asm__ ("x2") = Arg2;
  register UINT64 X3 __asm__ ("x3") = Arg3;
  register UINT64 X4 __asm__ ("x4") = 0;
  register UINT64 X5 __asm__ ("x5") = 0;
  register UINT64 X6 __asm__ ("x6") = 0;
  register UINT64 X7 __asm__ ("x7") = 0;

  __asm__ volatile (
    "dsb sy\n\tsmc #0"
    : "+r" (X0), "+r" (X1), "+r" (X2), "+r" (X3),
      "+r" (X4), "+r" (X5), "+r" (X6), "+r" (X7)
    :
    : "x8", "x9", "x10", "x11", "x12", "x13", "x14", "x15",
      "x16", "x17", "memory"
    );
  if (OutR1 != NULL) {
    *OutR1 = X1;
  }
  return X0;
}

STATIC VOID
ShengClearDloadAndSdi (
  VOID
  )
{
  UINT64 R1_64 = 0;
  UINT64 R1_32 = 0;
  UINT64 R1 = 0;
  UINT64 ScmBase;

  if ((ShengSmcCall4 (0xC2000601ULL, 1ULL, 0x02000601ULL, 0ULL, &R1_64) == 0ULL) &&
      (R1_64 == 1ULL)) {
    ScmBase = 0xC2000000ULL;
  } else if ((ShengSmcCall4 (0x82000601ULL, 1ULL, 0x02000601ULL, 0ULL, &R1_32) == 0ULL) &&
             (R1_32 == 1ULL)) {
    ScmBase = 0x82000000ULL;
  } else {
    ScmBase = 0xC2000000ULL;
  }

  (VOID)ShengSmcCall4 (ScmBase | 0x0109ULL, 2ULL, 1ULL, 0ULL, &R1);
  (VOID)ShengSmcCall4 (ScmBase | 0x0502ULL, 2ULL, 0x01FD9000ULL, 0ULL, &R1);
  (VOID)ShengSmcCall4 (ScmBase | 0x0110ULL, 2ULL, 0x10ULL, 0ULL, &R1);
}

STATIC INT32
SpmiWait (
  IN volatile UINT32 *Ch
  )
{
  UINT32 N;
  for (N = 0; N < SPMI_POLLS; N++) {
    UINT32 S = Ch[2]; /* STATUS at +0x08 */
    if ((S & 1U) != 0U) {
      return ((S & 0xEU) != 0U) ? 2 : 0;
    }
  }
  return 1;
}

STATIC INT32
SpmiFindPpid (
  IN  UINT32  Ppid,
  OUT INT32  *Owner
  )
{
  volatile UINT32 *Core = (volatile UINT32 *)(UINTN)SPMI_CORE_ADDR;
  volatile UINT32 *Cnfg = (volatile UINT32 *)(UINTN)SPMI_CNFG_ADDR;
  UINT32 Ver;
  UINT32 Apids;
  UINT32 I;
  INT32 Found = -1;
  INT32 FoundOwner = -1;

  Ver = Core[0];
  if ((Ver < 0x70000000U) || (Ver >= 0x80000000U)) {
    return -1;
  }
  Apids = Core[1] & 0x7FFU;
  if ((Apids == 0U) || (Apids > 1024U)) {
    return -1;
  }
  for (I = 0; I < Apids; I++) {
    UINT32 Map = Core[(0x2000U / 4U) + I];
    UINT32 Who;
    if (((Map >> 8) & 0xFFFU) != Ppid) {
      continue;
    }
    Who = Cnfg[I] & 7U;
    if ((Found < 0) || (Who == 0U)) {
      Found = (INT32)I;
      FoundOwner = (INT32)Who;
    }
  }
  if (Owner != NULL) {
    *Owner = FoundOwner;
  }
  return Found;
}

STATIC INT32
SpmiRead (
  IN  UINT32  Apid,
  IN  UINT8   Addr,
  IN  UINT8   ByteCount,
  OUT UINT32 *Value
  )
{
  volatile UINT32 *Obs = (volatile UINT32 *)(UINTN)SPMI_OBS_ADDR;
  volatile UINT32 *Ch = Obs + ((0x20U * (UINT32)Apid) / 4U);
  Ch[0] = (1U << 27) | ((UINT32)Addr << 4) | (UINT32)(ByteCount & 7U);
  __asm__ volatile ("dsb sy" ::: "memory");
  {
    INT32 Rc = SpmiWait (Ch);
    if (Rc != 0) {
      return Rc;
    }
  }
  *Value = Ch[6]; /* RDATA0 at +0x18 */
  return 0;
}

STATIC INT32
SpmiWrite (
  IN UINT32 Apid,
  IN UINT8  Addr,
  IN UINT8  ByteCount,
  IN UINT32 Value
  )
{
  volatile UINT32 *Chn = (volatile UINT32 *)(UINTN)SPMI_CHN_ADDR;
  volatile UINT32 *Ch = Chn + ((0x1000U * (UINT32)Apid) / 4U);
  Ch[4] = Value; /* WDATA0 at +0x10 */
  Ch[0] = ((UINT32)Addr << 4) | (UINT32)(ByteCount & 7U);
  __asm__ volatile ("dsb sy" ::: "memory");
  return SpmiWait (Ch);
}

STATIC INT32
ShengSetPmicRebootNormal (
  VOID
  )
{
  INT32 Owner = -1;
  INT32 Apid = SpmiFindPpid (SDAM0_PPID, &Owner);
  UINT32 Value = 0;
  UINT32 Next;
  INT32 Rc;

  if ((Apid < 0) || (Owner != 0)) {
    return 1;
  }
  Rc = SpmiRead ((UINT32)Apid, SDAM0_REBOOT_CELL, 0, &Value);
  if (Rc != 0) {
    return 2;
  }
  Next = Value & ~(UINT32)SDAM0_REBOOT_MASK;
  Rc = SpmiWrite ((UINT32)Apid, SDAM0_REBOOT_CELL, 0, Next);
  if (Rc != 0) {
    return 3;
  }
  return 0;
}

STATIC INT32
ShengSetSdam2Magic (
  VOID
  )
{
  INT32 Owner = -1;
  INT32 Apid = SpmiFindPpid (SDAM2_PPID, &Owner);
  UINT32 ReadBack = 0;
  UINT32 I;
  INT32 Rc;

  if ((Apid < 0) || (Owner != 0)) {
    return 10;
  }
  Rc = SpmiWrite ((UINT32)Apid, SDAM2_MAGIC_CELL, 3, (UINT32)SHKY_MAGIC);
  if (Rc != 0) {
    /* Some arbiter revisions require byte accesses to SDAM cells. */
    for (I = 0; I < 4; I++) {
      Rc = SpmiWrite ((UINT32)Apid, (UINT8)(SDAM2_MAGIC_CELL + I), 0,
                      (UINT32)((SHKY_MAGIC >> (8U * I)) & 0xFFU));
      if (Rc != 0) {
        return 11;
      }
    }
  }
  Rc = SpmiRead ((UINT32)Apid, SDAM2_MAGIC_CELL, 3, &ReadBack);
  if (Rc != 0) {
    return 12;
  }
  if (ReadBack != (UINT32)SHKY_MAGIC) {
    /* Retry using byte writes and verify byte by byte. */
    for (I = 0; I < 4; I++) {
      Rc = SpmiWrite ((UINT32)Apid, (UINT8)(SDAM2_MAGIC_CELL + I), 0,
                      (UINT32)((SHKY_MAGIC >> (8U * I)) & 0xFFU));
      if (Rc != 0) {
        return 13;
      }
    }
    Rc = SpmiRead ((UINT32)Apid, SDAM2_MAGIC_CELL, 3, &ReadBack);
    if ((Rc != 0) || (ReadBack != (UINT32)SHKY_MAGIC)) {
      return 14;
    }
  }
  return 0;
}

EFI_STATUS
EFIAPI
efi_main (
  IN EFI_HANDLE        ImageHandle,
  IN EFI_SYSTEM_TABLE *SystemTable
  )
{
  INT32 Rc;
  UINT64 R1 = 0;
  (VOID)ImageHandle;

  Rc = ShengSetPmicRebootNormal ();
  if (Rc != 0) {
    /* Normal-boot reason is best effort; the SDAM2 magic is authoritative. */
  }
  (VOID)Rc;

  /* Clear SDI / TCSR download state before the reset (HyperOS 3 on sheng). */
  ShengClearDloadAndSdi ();

  Rc = ShengSetSdam2Magic ();
  if (Rc != 0) {
    return EFI_DEVICE_ERROR;
  }

  /* Request a cold PSCI reset so the BootShim consumes SDAM2 on the next boot. */
  (VOID)ShengSmcCall4 (0x84000009ULL, 0ULL, 0ULL, 0ULL, &R1);
  if (SystemTable != NULL && SystemTable->RuntimeServices != NULL) {
    SystemTable->RuntimeServices->ResetSystem (EfiResetCold, EFI_SUCCESS, 0, NULL);
  }
  for (;;) {
    __asm__ volatile ("wfe");
  }
}
