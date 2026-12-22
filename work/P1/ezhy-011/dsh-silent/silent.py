from pathlib import Path

p = Path('UniXNU/package/UniXNUPkg/Library/UniXNULib/Boot.c')
s = p.read_text()

helper = '''STATIC EFI_SIMPLE_TEXT_OUTPUT_PROTOCOL  mSilentConOut;
STATIC EFI_SIMPLE_TEXT_OUTPUT_PROTOCOL  mSilentStdErr;
STATIC EFI_SIMPLE_TEXT_OUTPUT_PROTOCOL  *mSavedConOut;
STATIC EFI_SIMPLE_TEXT_OUTPUT_PROTOCOL  *mSavedStdErr;

STATIC
EFI_STATUS
EFIAPI
SilentOutputString (
  IN EFI_SIMPLE_TEXT_OUTPUT_PROTOCOL  *This,
  IN CHAR16                           *String
  )
{
  (VOID)This;
  (VOID)String;
  return EFI_SUCCESS;
}

STATIC
VOID
SilenceConOut (
  VOID
  )
{
  if (gST == NULL) {
    return;
  }
  mSavedConOut = gST->ConOut;
  if (mSavedConOut != NULL) {
    mSilentConOut = *mSavedConOut;
    mSilentConOut.OutputString = SilentOutputString;
    gST->ConOut = &mSilentConOut;
  }
  mSavedStdErr = gST->StdErr;
  if (mSavedStdErr != NULL) {
    mSilentStdErr = *mSavedStdErr;
    mSilentStdErr.OutputString = SilentOutputString;
    gST->StdErr = &mSilentStdErr;
  }
}

STATIC
VOID
RestoreConOut (
  VOID
  )
{
  if (gST == NULL) {
    return;
  }
  if (mSavedConOut != NULL) {
    gST->ConOut = mSavedConOut;
    mSavedConOut = NULL;
  }
  if (mSavedStdErr != NULL) {
    gST->StdErr = mSavedStdErr;
    mSavedStdErr = NULL;
  }
}

'''
anchor = 'EFI_STATUS\nUniXNUBootEntry ('
assert s.count(anchor) == 1
s = s.replace(anchor, helper + anchor, 1)

old = '''  Status       = gBS->StartImage (Image, &ExitDataSize, &ExitData);
  if (IsAndroid) UniXNUCardBootStage ("StartImage returned");'''
assert s.count(old) == 1
new = '''  if (IsAndroid) {
    SilenceConOut ();
  }
  Status       = gBS->StartImage (Image, &ExitDataSize, &ExitData);
  if (IsAndroid) {
    RestoreConOut ();
    UniXNUCardBootStage ("StartImage returned");
  }'''
s = s.replace(old, new, 1)
p.write_text(s)
