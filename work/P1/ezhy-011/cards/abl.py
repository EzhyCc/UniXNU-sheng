from pathlib import Path
lib=Path('UniXNU/package/UniXNUPkg/Library/UniXNULib')
p=lib/'UniXNULib.inf'
p.write_text(p.read_text().replace('  FdtLib','  FdtLib\n  HobLib'))
driver=(lib/'../../Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.c').read_text()
guid=driver[driver.index('STATIC CONST EFI_GUID mEntryArgHobGuid'):]
guid=guid[:guid.index('};')+2]
p=lib/'Inject.c'
s=p.read_text().replace('#include <Library/FdtLib.h>','#include <Library/FdtLib.h>\n#include <PiDxe.h>\n#include <Library/HobLib.h>\n'+guid)
old='    Status = EfiGetSystemConfigurationTable (&gFdtTableGuid, &Base);'
assert s.count(old)==1
s=s.replace(old,'''    // Match UniXNURamDiskDxe: SEC saved the original ABL x0 in the entry HOB.
    if (Entry->Type == UniXNUEntryLinux && Entry->Id != NULL &&
        AsciiStrCmp (Entry->Id, "android") == 0) {
      EFI_HOB_GUID_TYPE *Hob = GetFirstGuidHob (&mEntryArgHobGuid);
      if (Hob == NULL || GET_GUID_HOB_DATA_SIZE (Hob) < sizeof (UINT64)) {
        return EFI_NOT_FOUND;
      }
      UINT64 Dtb = ReadUnaligned64 ((CONST UINT64 *)GET_GUID_HOB_DATA (Hob));
      if (Dtb == 0 || (Dtb & 3) != 0) return EFI_COMPROMISED_DATA;
      Base = (VOID *)(UINTN)Dtb;
      Status = EFI_SUCCESS;
    } else {
      Status = EfiGetSystemConfigurationTable (&gFdtTableGuid, &Base);
    }''')
p.write_text(s)
p=lib/'Boot.c'
p.write_text(p.read_text().replace('EzhyStage = "DTB"','EzhyStage = "ABL DTB"').replace('Bounds[1] <= Bounds[0] ||','Bounds[1] <= Bounds[0] || Bounds[1] - Bounds[0] < 8 ||'))