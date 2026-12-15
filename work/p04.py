from pathlib import Path
root=Path("package/UniXNUPkg")
def change(p,a,b):
 q=p.with_suffix(".c.pre04")
 if not q.exists():q.write_bytes(p.read_bytes())
 s=q.read_text()
 assert s.count(a)==1
 p.write_text(s.replace(a,b))
lib=root/"Library/UniXNULib"
change(lib/"Menu.c","  UniXNUUiDrawFrame (Ui, Config);","  RotateMs = 0;\n  RemainingMs = -1;\n  UniXNUUiDrawFrame (Ui, Config);")
change(root/"Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.c","mMedia.MediaId          = 1;", """mMedia.MediaId = (UINT32)mSourceBytes & 0x3fffffffU;
  if (mSourceBytes >= 8 && CompareMem (mRamBase, "UNXNFAT1", 8)==0) mMedia.MediaId |= 0x80000000U;
  for (UINTN Off=4096; Off+8 <= mSourceBytes; Off+=4096) {
    if (CompareMem (mRamBase+Off, "UNXNFAT1", 8)==0) { mMedia.MediaId |= 0x40000000U; break; }
  }""")
change(lib/"Config.c",'L"P03 R%u C%08x K%08x", R,C,K);','''L"P04 R%u C%08x K%08x", R,C,K);
      EFI_BLOCK_IO_PROTOCOL *Io = NULL;
      EFI_HANDLE *B = NULL;
      UINTN Num = 0;
      if (!EFI_ERROR (gBS->LocateHandleBuffer (ByProtocol, &gEfiBlockIoProtocolGuid, NULL, &Num, &B))) {
        for (J=0; J<Num; J++) {
          EFI_DEVICE_PATH_PROTOCOL *D = DevicePathFromHandle (B[J]);
          if (D && DevicePathType(D)==HARDWARE_DEVICE_PATH && DevicePathSubType(D)==HW_VENDOR_DP && DevicePathNodeLength(D)>=sizeof(VENDOR_DEVICE_PATH) && CompareGuid (&((VENDOR_DEVICE_PATH *)D)->Guid, &G) && !EFI_ERROR(gBS->HandleProtocol(B[J], &gEfiBlockIoProtocolGuid, (VOID **)&Io))) {
            UnicodeSPrint(Label,sizeof(Label),L"P04 M%08x C%08x K%08x", Io->Media->MediaId,C,K);
            break;
          }
        }
        FreePool(B);
      }''')
