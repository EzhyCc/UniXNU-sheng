from pathlib import Path
p=Path('/root/sheng/p0-work/package/UniXNUPkg/Library/UniXNULib/Config.c')
s=p.read_text()
assert '"timeout = 10\\n"' in s
s=s.replace('"timeout = 10\\n"','"timeout = 300\\n"\n  "fallback_timeout = 300\\n"',1)
s=s.replace('#include <Library/FdtLib.h>','#include <Library/FdtLib.h>\n#include <Protocol/BlockIo.h>\n#include <Protocol/DevicePath.h>',1)
old='UnicodeSPrint (Label, sizeof (Label), L"built-in configuration");'
new="""{
      EFI_HANDLE *Bs = NULL, *Fs = NULL;
      UINTN Bn = 0, Fn = 0, J, Old = 0, Ram = 0;
      EFI_GUID RamGuid = { 0xA9C6827C, 0x1BD8, 0x410C, { 0x88, 0x5A, 0xC4, 0x65, 0x00, 0xF7, 0xD8, 0x36 } };
      if (!EFI_ERROR (gBS->LocateHandleBuffer (ByProtocol, &gEfiBlockIoProtocolGuid, NULL, &Bn, &Bs))) {
        for (J = 0; J < Bn; J++) {
          EFI_DEVICE_PATH_PROTOCOL *Dp = DevicePathFromHandle (Bs[J]);
          while (Dp != NULL && !IsDevicePathEnd (Dp)) {
            if (DevicePathType (Dp) == HARDWARE_DEVICE_PATH && DevicePathSubType (Dp) == HW_VENDOR_DP &&
                DevicePathNodeLength (Dp) >= sizeof (VENDOR_DEVICE_PATH) &&
                CompareGuid (&((VENDOR_DEVICE_PATH *)Dp)->Guid, &RamGuid)) Ram++;
            Dp = NextDevicePathNode (Dp);
          }
        }
      }
      if (!EFI_ERROR (gBS->LocateHandleBuffer (ByProtocol, &gEfiSimpleFileSystemProtocolGuid, NULL, &Fn, &Fs))) {
        for (J = 0; J < Fn; J++) if (UniXNUFileExists (Fs[J], L"\\\\EFI\\\\UniXNU\\\\unixnu.toml")) Old++;
      }
      if (Bs != NULL) FreePool (Bs);
      if (Fs != NULL) FreePool (Fs);
      UnicodeSPrint (Label, sizeof (Label), L"diag ram=%u fs=%u old=%u", (UINT32)Ram, (UINT32)Fn, (UINT32)Old);
    }"""
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('diagnostic source prepared')
