from pathlib import Path
lib=Path('UniXNU/package/UniXNUPkg/Library/UniXNULib')
p=lib/'UniXNULib.inf'
p.write_text(p.read_text().replace('[Guids]','[Guids]\n  gEfiGlobalVariableGuid\n  gEfiImageSecurityDatabaseGuid'))
p=lib/'Boot.c'
s=p.read_text().replace('#include "Internal.h"', '''#include "Internal.h"
#include <Guid/GlobalVariable.h>
#include <Guid/ImageAuthentication.h>

// Read only. Missing variables and absent audit records are unknown, not disabled.
STATIC CHAR8 AuthStatus[80];
STATIC UINTN AuditCount(UINT32 *Last) {
  EFI_IMAGE_EXECUTION_INFO_TABLE *Table = NULL;
  *Last = 99;
  if (EFI_ERROR(EfiGetSystemConfigurationTable(&gEfiImageSecurityDatabaseGuid,(VOID **)&Table)) ||
      !Table || Table->NumberOfImages > 128) return MAX_UINTN;
  UINT8 *Record = (UINT8 *)(Table + 1);
  for (UINTN I = 0; I < Table->NumberOfImages; I++) {
    UINT32 Length = ReadUnaligned32((CONST UINT32 *)(Record+4));
    if (Length < 8 || Length > SIZE_64KB) return MAX_UINTN;
    *Last = ReadUnaligned32((CONST UINT32 *)Record);
    Record += Length;
  }
  return Table->NumberOfImages;
}
STATIC CHAR8 ModeFlag(CHAR16 *Name) {
  UINT8 Value = 0;
  UINTN Size = sizeof(Value);
  if (EFI_ERROR(gRT->GetVariable(Name,&gEfiGlobalVariableGuid,NULL,&Size,&Value)) ||
      Size != 1 || Value > 1) return '?';
  return Value ? '1' : '0';
}
''')
key='  Status = gBS->LoadImage (FALSE, ImageHandle, Path, NULL, 0, &Image);'
assert s.count(key)==1
s=s.replace(key,'''  UINT32 Action;
  UINTN Before = AuditCount(&Action);
'''+key+'''
  if (Status == EFI_ACCESS_DENIED && Entry->Type == UniXNUEntryLinux) {
    UINTN After = AuditCount(&Action);
    UINTN DbSize = 0;
    EFI_STATUS DbStatus = gRT->GetVariable(L"db",&gEfiImageSecurityDatabaseGuid,NULL,&DbSize,NULL);
    CHAR8 Db[16];
    if (DbStatus == EFI_BUFFER_TOO_SMALL) AsciiSPrint(Db,sizeof(Db),"%u",(UINT32)DbSize);
    else AsciiSPrint(Db,sizeof(Db),"%a",DbStatus == EFI_NOT_FOUND ? "none" : "?");
    AsciiSPrint(AuthStatus,sizeof(AuthStatus),"Load SB%c SM%c DB%a A%u",
                ModeFlag(L"SecureBoot"),ModeFlag(L"SetupMode"),Db,
                Before < 128 && After == Before + 1 ? Action : 99U);
    EzhyStage = AuthStatus;
  }''')
p.write_text(s)
p=lib/'Main.c'
s=p.read_text()
key='    UnicodeSPrint (Ui.Notice, sizeof (Ui.Notice), L"%s / %a / %r (0x%x)", Entry->Title, EzhyStage, Status, (UINT32)Status);'
assert key in s
p.write_text(s.replace(key,'''    if (Status == EFI_ACCESS_DENIED && Entry->Type == UniXNUEntryLinux) {
      UnicodeSPrint(Ui.Notice,sizeof(Ui.Notice),L"0xF %a",EzhyStage);
    } else {
'''+key+'''
    }'''))
