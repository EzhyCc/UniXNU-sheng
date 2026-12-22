from pathlib import Path
out=Path(__file__).parent/'early'
pkg=Path('uefi-sheng/Platforms/Xiaomi/shengPkg')
def insert(file,anchor,code):
    s=file.read_text()
    assert s.count(anchor)==1,anchor
    file.write_text(s.replace(anchor,code+'\n'+anchor))
# Reuse the platform DEBUG serial framebuffer; do not change watchdog settings.
sec=pkg/'Library/ShengPlatformSecLib/ShengPlatformSecLib.c'
dxe=pkg/'Drivers/ShengBootGuardDxe/ShengBootGuardDxe.c'
def marker(path,anchor,label):
    insert(path,anchor,'''  DEBUG ((DEBUG_ERROR, "\\n=== EZHY '''+label+''' ===\\n"));
  {
    UINT64 Start = ShengBootTicks ();
    UINT64 Delay = ShengBootFrequency () / 3;
    while (ShengBootTicks () - Start < Delay) { __asm__ volatile ("yield"); }
  }''')
marker(sec,'  uint8_t Before','02 SEC')
marker(sec,'  CONST UINT16 MdpStreams','03 MEM')
marker(dxe,'  Deadline =','04 DXE')
lib=Path('UniXNU/package/UniXNUPkg/Library/UniXNULib')
main=lib/'Main.c'
insert(main,'  UniXNUUiInit (&Config, &Ui);','  UniXNULog ("EZHY 05 CONFIG");')
insert(main,'  Countdown = TRUE;', '''  if (Ui.Mode == UniXNUUiGraphics && Ui.Gop != NULL) {
    EFI_GRAPHICS_OUTPUT_BLT_PIXEL White = {255,255,255,0};
    EFI_GRAPHICS_OUTPUT_BLT_PIXEL Black = {0,0,0,0};
    if (Ui.Width >= 720 && Ui.Height >= 200) {
      Ui.Gop->Blt(Ui.Gop,&Black,EfiBltVideoFill,0,0,0,0,720,200,0);
      for (UINTN N=0; N<5; N++) {
        Ui.Gop->Blt(Ui.Gop,&White,EfiBltVideoFill,0,0,32+N*136,40,96,120,0);
      }
      gBS->Stall(800000);
    }
  }''')
# Preserve auth status, mark the initial menu, no writes to persistent storage.
menu=lib/'Menu.c'
insert(menu,'  PaintCards(&Fb', '''  if (Ms >= 0 && Ui->Notice[0] == 0) {
    AsciiSPrint(Status,sizeof(Status),"06 MENU  /  HyperOS  %u s",(UINT32)((Ms+999)/1000));
  }''')
