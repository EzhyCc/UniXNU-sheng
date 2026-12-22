from pathlib import Path
lib = Path('UniXNU/package/UniXNUPkg/Library/UniXNULib')
p = lib/'UniXNULib.inf'
s = p.read_text().replace('  MdePkg/MdePkg.dec','  MdePkg/MdePkg.dec\n  CryptoPkg/CryptoPkg.dec').replace('  BaseLib','  BaseCryptLib\n  BaseLib',1).replace('[Guids]','[Guids]\n  gEfiCertX509Guid')
p.write_text(s)
p = lib/'Menu.c'
s = p.read_text()
anchor = '#include "Cards.h"'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
#include <Guid/ImageAuthentication.h>
#include <Library/BaseCryptLib.h>

STATIC BOOLEAN mDbShown;

STATIC VOID
DbPage (UNIXNU_UI *Ui, CONST CHAR8 *Label, CONST CHAR8 *Detail)
{
  SHARKY_FB Fb = {NULL,3048,2032,3048,SharkyPixelBgrx};
  if (Ui->Mode != UniXNUUiGraphics || Ui->Gop == NULL ||
      Ui->Width != Fb.Width || Ui->Height != Fb.Height) return;
  Fb.Pixels = AllocateZeroPool (Fb.Width * Fb.Height * sizeof (*Fb.Pixels));
  if (Fb.Pixels == NULL) return;
  SharkyDrawUtf8Text (&Fb,&gSharkyFontLg,"UEFI db / SHA-256",0,730,Fb.Width,1,1,1,0xFFFFFF);
  SharkyDrawUtf8Text (&Fb,&gSharkyFontSm,Label,0,880,Fb.Width,1,1,1,0xFFFFFF);
  SharkyDrawUtf8Text (&Fb,&gSharkyFontSm,Detail,0,980,Fb.Width,1,1,1,0xFFFFFF);
  SharkyDrawUtf8Text (&Fb,&gSharkyFontSm,"Enter / Next",0,1140,Fb.Width,1,1,1,0xFFFFFF);
  EFI_STATUS Status = Ui->Gop->Blt (Ui->Gop,(EFI_GRAPHICS_OUTPUT_BLT_PIXEL *)Fb.Pixels,
                                         EfiBltBufferToVideo,0,0,0,0,Fb.Width,Fb.Height,0);
  FreePool (Fb.Pixels);
  if (EFI_ERROR (Status)) return;
  if (gST->ConIn == NULL || gST->ConIn->WaitForKey == NULL) {
    gBS->Stall (5000000);
    return;
  }
  EFI_INPUT_KEY Key;
  UINTN Index;
  while (!EFI_ERROR (gBS->WaitForEvent (1,&gST->ConIn->WaitForKey,&Index))) {
    if (!EFI_ERROR (gST->ConIn->ReadKeyStroke (gST->ConIn,&Key)) &&
        (Key.UnicodeChar == CHAR_CARRIAGE_RETURN || Key.UnicodeChar == CHAR_LINEFEED)) break;
  }
}

STATIC VOID
ShowDb (UNIXNU_UI *Ui)
{
  UINTN Size = 0;
  EFI_STATUS Status = gRT->GetVariable (L"db",&gEfiImageSecurityDatabaseGuid,NULL,&Size,NULL);
  if (Status != EFI_BUFFER_TOO_SMALL || Size < sizeof (EFI_SIGNATURE_LIST) || Size > SIZE_1MB) {
    DbPage (Ui,"db unavailable","GetVariable failed or size out of range");
    return;
  }
  UINT8 *Data = AllocatePool (Size);
  if (Data == NULL) return;
  Status = gRT->GetVariable (L"db",&gEfiImageSecurityDatabaseGuid,NULL,&Size,Data);
  UINTN Offset = 0;
  UINTN Count = 0;
  if (!EFI_ERROR (Status)) {
    while (Size - Offset >= sizeof (EFI_SIGNATURE_LIST)) {
      EFI_SIGNATURE_LIST List;
      CopyMem (&List,Data+Offset,sizeof (List));
      if (List.SignatureListSize < sizeof (List) || List.SignatureListSize > Size-Offset ||
          List.SignatureHeaderSize > List.SignatureListSize-sizeof (List) ||
          List.SignatureSize <= sizeof (EFI_GUID)) break;
      UINTN Start = sizeof (List)+List.SignatureHeaderSize;
      if ((List.SignatureListSize-Start)%List.SignatureSize != 0) break;
      if (CompareGuid (&List.SignatureType,&gEfiCertX509Guid)) {
        for (UINTN I=Start; I<List.SignatureListSize; I+=List.SignatureSize) {
          UINT8 Digest[32];
          CHAR8 Hex[65];
          CHAR8 Label[64];
          BOOLEAN HasDigest = Sha256HashAll (Data+Offset+I+sizeof (EFI_GUID),
                                            List.SignatureSize-sizeof (EFI_GUID),Digest);
          AsciiSPrint (Label,sizeof (Label),"Certificate %u  /  db %u bytes",(UINT32)++Count,(UINT32)Size);
          if (HasDigest) {
            CONST CHAR8 *Digits = "0123456789ABCDEF";
            for (UINTN J=0; J<sizeof (Digest); J++) {
              Hex[2*J] = Digits[Digest[J]>>4];
              Hex[2*J+1] = Digits[Digest[J]&15];
            }
            Hex[64] = 0;
          }
          DbPage (Ui,Label,HasDigest ? Hex : "SHA-256 failed");
        }
      }
      Offset += List.SignatureListSize;
    }
  }
  if (EFI_ERROR (Status) || Offset != Size || Count == 0) {
    DbPage (Ui,"db read incomplete","No certificate or invalid signature list");
  }
  FreePool (Data);
}
''')
anchor='  BOOLEAN Cards = RenderCards(Ui,Config,Selected,RemainingMs);'
assert s.count(anchor)==1
s=s.replace(anchor,'''  if (!mDbShown && Config->EntryCount == 4 && Config->Entries[0].Id != NULL &&
      AsciiStrCmp (Config->Entries[0].Id,"android") == 0) {
    mDbShown = TRUE;
    ShowDb (Ui);
    if (HasInput) RemainingMs = -1;
  }
'''+anchor)
p.write_text(s)
