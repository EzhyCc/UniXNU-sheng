from pathlib import Path
p=Path('uefi-sheng/Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c')
s=p.read_text().replace('ShengInitrd (CONST VOID *Fdt, SHENG_RAM_RANGE *Range)','ShengInitrd (CONST VOID *Fdt, SHENG_RAM_RANGE *Range, BOOLEAN UseMailbox)').replace('if (Mailbox[0] ==','if (UseMailbox && Mailbox[0] ==')
s=s.replace('SHENG_RAM_RANGE Inputs[2];','SHENG_RAM_RANGE Inputs[3];\n  UINTN InputCount = 2;').replace('ShengInitrd (Fdt, &Inputs[0])','ShengInitrd (Fdt, &Inputs[0], TRUE)').replace('ARRAY_SIZE (Inputs)','InputCount')
s=s.replace('  Inputs[1] =','''  // Preserve the ABL ramdisk alongside the embedded FAT.
  if (ShengInitrd (Fdt, &Inputs[2], FALSE) &&
      (Inputs[2].Base != Inputs[0].Base || Inputs[2].End != Inputs[0].End)) {
    InputCount++;
  }
  Inputs[1] =''')
p.write_text(s)
p=Path('UniXNU/package/UniXNUPkg/Library/UniXNULib/Boot.c')
s=p.read_text().replace('#include <Guid/Fdt.h>','#include <Guid/Fdt.h>\n#include <Library/FdtLib.h>')
s=s.replace('  if (Entry->Initrd != NULL) {','''  // Android needs the live ABL ramdisk including bootconfig.
  if (Entry->Type == UniXNUEntryLinux && Entry->Id != NULL &&
      AsciiStrCmp (Entry->Id, "android") == 0) {
    if (Fdt == NULL || Entry->Initrd != NULL) {
      Status = EFI_INVALID_PARAMETER;
      goto Done;
    }
    INT32 Node = FdtPathOffset (Fdt, "/chosen");
    UINT64 Bounds[2];
    for (UINTN I = 0; I < 2; I++) {
      INT32 Len;
      CONST VOID *V = Node < 0 ? NULL : FdtGetProp (Fdt, Node,
        I ? "linux,initrd-end" : "linux,initrd-start", &Len);
      if (V == NULL || (Len != 4 && Len != 8)) {
        UniXNULog ("Android: missing ABL initrd");
        Status = EFI_NOT_FOUND;
        goto Done;
      }
      Bounds[I] = Len == 4 ? Fdt32ToCpu (ReadUnaligned32 (V)) :
                              Fdt64ToCpu (ReadUnaligned64 (V));
    }
    if (Bounds[0] < 0x80000000ULL || Bounds[1] > 0x100000000ULL ||
        Bounds[1] <= Bounds[0] || Bounds[1] - Bounds[0] > SIZE_256MB ||
        ReadUnaligned64 ((VOID *)(UINTN)Bounds[0]) == 0x315441464E584E55ULL) {
      Status = EFI_COMPROMISED_DATA;
      goto Done;
    }
    Status = UniXNUInstallInitrd ((VOID *)(UINTN)Bounds[0],
                                 Bounds[1] - Bounds[0], &InitrdHandle);
    if (EFI_ERROR (Status)) {
      goto Done;
    }
  }

  if (Entry->Initrd != NULL) {''')
assert 'missing ABL' in s
p.write_text(s)
