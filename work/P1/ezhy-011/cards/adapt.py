from pathlib import Path
out=Path(__file__).parent
p=Path('UniXNU/package/UniXNUPkg/Library/UniXNULib/Menu.c')
s=p.read_text()
for name in ['SharkyBootMenu.h','SharkyBootMenuFont.h','Cards.h']:
    p.with_name(name).write_bytes((out/name).read_bytes())
s=s.replace('#include "Internal.h"', '''#include "Internal.h"
#define SHARKY_UEFI_TYPES
#include "Cards.h"

STATIC BOOLEAN
RenderCards (UNIXNU_UI *Ui, UNIXNU_CONFIG *Config, UINTN Selected, INTN Ms)
{
  SHARKY_FB Fb = {NULL,3048,2032,3048,SharkyPixelBgrx};
  CHAR8 Status[128];
  if (Ui->Mode != UniXNUUiGraphics || Ui->Gop == NULL ||
      Ui->Width != Fb.Width || Ui->Height != Fb.Height || Config->EntryCount != 4) return FALSE;
  CONST CHAR8 *Ids[] = {"android","xnu","reset","shutdown"};
  for (UINTN I=0; I<4; I++) {
    if (!Config->Entries[I].Id || AsciiStrCmp(Config->Entries[I].Id,Ids[I])) return FALSE;
  }
  Fb.Pixels = AllocatePool (3048 * 2032 * 4);
  if (!Fb.Pixels) return FALSE;
  if (Ms < 0) {
    AsciiSPrint(Status,sizeof(Status),"已暂停倒计时  ·  请选择要进入的系统");
  } else {
    AsciiSPrint(Status,sizeof(Status),"%u 秒后自动启动 %a",(UINT32)((Ms+999)/1000),
                Config->DefaultIndex == 0 ? "HyperOS" : "macOS");
  }
  PaintCards(&Fb,(UINT32)Selected,(UINT32)Config->DefaultIndex,Status,
             Ms > 0 && Config->Timeout > 0 ? (UINT32)(Ms / Config->Timeout) : 0);
  EFI_STATUS Result = Ui->Gop->Blt(Ui->Gop,(EFI_GRAPHICS_OUTPUT_BLT_PIXEL *)Fb.Pixels,
                                 EfiBltBufferToVideo,0,0,0,0,Fb.Width,Fb.Height,0);
  FreePool(Fb.Pixels);
  return !EFI_ERROR(Result);
}
''')
s=s.replace('  UniXNUUiDrawFrame (Ui, Config);','  BOOLEAN Cards = RenderCards(Ui,Config,Selected,RemainingMs);\n  if (!Cards) {\n  UniXNUUiDrawFrame (Ui, Config);',1).replace('  UniXNULog (\n    "menu: shown','  }\n  UniXNULog (\n    "menu: shown',1)
s=s.replace('      DrawCountdown (Ui, Config, RemainingMs, HasInput);','''      if (Cards) {
        if (LastShownSecond != -2 && !RenderCards(Ui,Config,Selected,RemainingMs)) {
          Cards = FALSE;
          UniXNUUiDrawFrame(Ui,Config);
          for (Index=0; Index<Count; Index++) UniXNUUiDrawEntry(Ui,Config,Index,Index==Selected);
        }
      }
      if (!Cards) DrawCountdown (Ui, Config, RemainingMs, HasInput);''')
s=s.replace('    if (Selected != Previous) {','''    if (Cards && Selected != Previous) LastShownSecond = -3;
    if (!Cards && Selected != Previous) {''',1)
p.write_text(s)