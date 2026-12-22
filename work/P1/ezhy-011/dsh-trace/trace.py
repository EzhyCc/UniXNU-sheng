from pathlib import Path
p = Path('UniXNU/package/UniXNUPkg/Library/UniXNULib/Boot.c')
s = p.read_text()
helper = '''STATIC
VOID
TraceStage (
  IN BOOLEAN On,
  IN CONST CHAR8 *Stage
  )
{
  CHAR16 Line[96];
  if (!On || gST == NULL || gST->ConOut == NULL) return;
  UnicodeSPrint (Line, sizeof (Line), L"\\r[EZHY] %a                    ", Stage);
  gST->ConOut->OutputString (gST->ConOut, Line);
  gBS->Stall (100000);
}

#define EZHY_TRACE(x) do { TraceStage (IsAndroid, (x)); EzhyStage = (x); } while (0)

'''
anchor = 'EFI_STATUS\nUniXNUBootEntry ('
assert s.count(anchor) == 1
s = s.replace(anchor, helper + anchor)
old = '  EzhyStage = "Entry";\n  UniXNULog ("boot: entry'
assert s.count(old) == 1
s = s.replace(old, '''  BOOLEAN IsAndroid = (Entry->Type == UniXNUEntryLinux && Entry->Id != NULL &&
                       AsciiStrCmp (Entry->Id, "android") == 0);
  EZHY_TRACE ("Entry");
  UniXNULog ("boot: entry''')
import re
for name in ['ABL DTB','ABL initrd','Range','LoadFile2','Path','LoadImage','StartImage']:
    pat = re.compile(r'^(\s*)EzhyStage = "' + re.escape(name) + r'";', re.M)
    s, n = pat.subn(r'\1EZHY_TRACE ("' + name + '");', s)
    assert n == 1, (name, n)
old = '  if ((Entry->Args != NULL) &&'
assert s.count(old) == 1
s = s.replace(old, '  EZHY_TRACE ("LoadImage OK");\n\n' + old)
old = '  Status       = gBS->StartImage (Image, &ExitDataSize, &ExitData);\n'
assert s.count(old) == 1
s = s.replace(old, old + '  EZHY_TRACE ("StartImage returned");\n')
p.write_text(s)
