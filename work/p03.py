from pathlib import Path
p=Path("package/UniXNUPkg/Library/UniXNULib/Config.c")
s=p.read_text()
a=s.index("      EFI_HANDLE *Bs")
b=s.index("\n    }",a)
p.with_suffix(".c.precrc").write_text(s)
s=s[:a]+r'''      EFI_HANDLE *Fs = NULL;
      UINTN Fn = 0, J, N = 0;
      UINT32 C = 0, K = 0, R = 0;
      VOID *Buf = NULL;
      EFI_GUID G = { 0xA9C6827C, 0x1BD8, 0x410C, { 0x88, 0x5A, 0xC4, 0x65, 0x00, 0xF7, 0xD8, 0x36 } };
      if (!EFI_ERROR (gBS->LocateHandleBuffer (ByProtocol, &gEfiSimpleFileSystemProtocolGuid, NULL, &Fn, &Fs))) {
        for (J = 0; J < Fn; J++) {
          EFI_DEVICE_PATH_PROTOCOL *D = DevicePathFromHandle (Fs[J]);
          if (EFI_ERROR (UniXNUReadFile (Fs[J], L"\\EFI\\UniXNU\\unixnu.toml", &Buf, &N))) continue;
          gBS->CalculateCrc32 (Buf, N, &C);
          FreePool (Buf);
          while (D != NULL && !IsDevicePathEnd (D)) {
            if (DevicePathType (D)==HARDWARE_DEVICE_PATH && DevicePathSubType (D)==HW_VENDOR_DP && DevicePathNodeLength (D)>=sizeof (VENDOR_DEVICE_PATH) && CompareGuid (&((VENDOR_DEVICE_PATH *)D)->Guid, &G)) R=1;
            D=NextDevicePathNode (D);
          }
          Buf=NULL;
          if (!EFI_ERROR (UniXNUReadFile (Fs[J], L"\\EFI\\UniXNU\\Payloads\\kernel.macho", &Buf, &N))) {
            gBS->CalculateCrc32 (Buf, N, &K);
            FreePool (Buf);
          }
          break;
        }
        FreePool (Fs);
      }
      UnicodeSPrint (Label, sizeof (Label), L"P03 R%u C%08x K%08x", R,C,K);'''+s[b:]
p.write_text(s)
