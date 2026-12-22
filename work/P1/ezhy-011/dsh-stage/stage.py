from pathlib import Path
import re

lib = Path('UniXNU/package/UniXNUPkg/Library/UniXNULib')

# ---- Menu.c: expose the card renderer as a boot-stage status line ----
p = lib / 'Menu.c'
s = p.read_text()
anchor = 'STATIC BOOLEAN\nRenderCards ('
assert s.count(anchor) == 1
s = s.replace(anchor, '''STATIC UNIXNU_UI *mCardUi;
STATIC UNIXNU_CONFIG *mCardConfig;
STATIC UINTN mCardSelected;
STATIC CONST CHAR8 *mCardStage;

''' + anchor, 1)
old = '''  if (Ms == -99) {
    AsciiSPrint(Status,sizeof(Status),"HyperOS / Boot...");
  } else if (Ui->Notice[0] != 0) {'''
assert s.count(old) == 1, 'status block'
s = s.replace(old, '''  if (Ms == -98 && mCardStage != NULL) {
    AsciiSPrint(Status,sizeof(Status),"BOOT: %a",mCardStage);
  } else if (Ms == -99) {
    AsciiSPrint(Status,sizeof(Status),"HyperOS / Boot...");
  } else if (Ui->Notice[0] != 0) {''', 1)
end = '\n#define TICK_MS'
assert s.count(end) == 1
s = s.replace(end, '''
VOID
UniXNUCardBootStage (
  IN CONST CHAR8 *Stage
  )
{
  mCardStage = Stage;
  if (mCardUi != NULL && mCardConfig != NULL) {
    RenderCards (mCardUi, mCardConfig, mCardSelected, -98);
  }
}
''' + end, 1)
old = '  if (Cards && Selected == 0) {'
assert s.count(old) == 1
s = s.replace(old, '''  if (Cards) {
    mCardUi = Ui;
    mCardConfig = Config;
    mCardSelected = Selected;
  }
''' + old, 1)
p.write_text(s)

# ---- Boot.c: update the status line before each Android boot stage ----
p = lib / 'Boot.c'
s = p.read_text()
anchor = '#include "Internal.h"\n'
assert s.count(anchor) == 1
s = s.replace(anchor, '''#include "Internal.h"
VOID UniXNUCardBootStage (IN CONST CHAR8 *Stage);
''', 1)
old = '  EzhyStage = "Entry";'
assert s.count(old) == 1
s = s.replace(old, '''  BOOLEAN IsAndroid = (Entry->Type == UniXNUEntryLinux && Entry->Id != NULL &&
                       AsciiStrCmp (Entry->Id, "android") == 0);
''' + old, 1)
for name in ['ABL DTB','ABL initrd','Range','LoadFile2','Path','LoadImage','StartImage']:
    pat = re.compile(r'^(\s*)EzhyStage = "' + re.escape(name) + r'";', re.M)
    s, n = pat.subn(r'\1EzhyStage = "' + name + r'";\n\1if (IsAndroid) UniXNUCardBootStage (EzhyStage);', s)
    assert n == 1, (name, n)
old = '  if ((Entry->Args != NULL) &&'
assert s.count(old) == 1
s = s.replace(old, '  if (IsAndroid) UniXNUCardBootStage ("LoadImage OK");\n\n' + old, 1)
old = '  Status       = gBS->StartImage (Image, &ExitDataSize, &ExitData);\n'
assert s.count(old) == 1
s = s.replace(old, old + '  if (IsAndroid) UniXNUCardBootStage ("StartImage returned");\n', 1)
p.write_text(s)
