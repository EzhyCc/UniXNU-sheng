from pathlib import Path
lib=Path('UniXNU/package/UniXNUPkg/Library/UniXNULib')
p=lib/'Boot.c'
s=p.read_text().replace('#include "Internal.h"','#include "Internal.h"\nCONST CHAR8 *EzhyStage = "Entry";')
for key,label in [('UniXNULog ("boot: entry','Entry'),('Status = UniXNUPrepareDeviceTree','DTB'),('INT32 Node = FdtPathOffset','ABL initrd'),('if (Bounds[0] <','Range'),('Status = UniXNUInstallInitrd ((VOID','LoadFile2'),('Path = UniXNUResolveImagePath','Path'),('Status = gBS->LoadImage','LoadImage'),('Status       = gBS->StartImage','StartImage')]:
    assert key in s,key
    s=s.replace(key,'EzhyStage = "' + label + '";\n  '+key,1)
p.write_text(s)
p=lib/'Main.c'
s=p.read_text().replace('#include "Internal.h"','#include "Internal.h"\nextern CONST CHAR8 *EzhyStage;')
s=s.replace('L"\'%s\' returned: %r", Entry->Title, Status','L"%s / %a / %r (0x%x)", Entry->Title, EzhyStage, Status, (UINT32)Status')
assert 'Entry->Title, EzhyStage' in s
p.write_text(s)
p=lib/'Menu.c'
s=p.read_text().replace('  if (Ms < 0) {','''  if (Ui->Notice[0] != 0) {
    AsciiSPrint(Status,sizeof(Status),"%s",Ui->Notice);
  } else if (Ms < 0) {''')
s=s.replace('if ((Key.ScanCode == SCAN_UP) ||','if ((Cards && Key.ScanCode == SCAN_LEFT) || (Key.ScanCode == SCAN_UP) ||',1)
p.write_text(s)
s=s.replace('  if (Ui->Notice[0] != 0) {','''  if (Ms == -99) {
    AsciiSPrint(Status,sizeof(Status),"HyperOS / Boot...");
  } else if (Ui->Notice[0] != 0) {''')
s=s.replace('  return Selected;', '''  if (Cards && Selected == 0) {
    RenderCards(Ui,Config,Selected,-99);
    gBS->Stall(400000);
  }
  return Selected;''',1)
p.write_text(s)
