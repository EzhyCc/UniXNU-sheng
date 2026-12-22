/* SPMI routines adapted from EZHY-011 hyperos/HyperOsReset.c.
   Only the boot-selection mailbox is needed. Use standard firmware reset. */
#define SHKY_MAGIC             0x594B4853ULL  /* "SHKY" LE */
#define SDAM2_PPID             0x085U
#define SDAM2_MAGIC_CELL       0x70U

#define SPMI_CORE_ADDR         0x0C400000ULL
#define SPMI_CNFG_ADDR         0x0C42D000ULL
#define SPMI_OBS_ADDR          0x0C440000ULL
#define SPMI_CHN_ADDR          0x0C500000ULL
#define SPMI_POLLS             100000U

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


STATIC EFI_STATUS
RunNativeHyperOs (VOID)
{
  if (ShengSetSdam2Magic () != 0) {
    return EFI_DEVICE_ERROR;
  }
  gRT->ResetSystem (EfiResetCold, EFI_SUCCESS, 0, NULL);
  return EFI_DEVICE_ERROR;
}
