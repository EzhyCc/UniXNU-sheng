from pathlib import Path
import sys

output = Path(sys.argv[1])
lib = Path("UniXNU/package/UniXNUPkg/Library/UniXNULib")
helper = (output.parent / "hyperos/HyperOsReset.c").read_text()
spmi = helper[helper.index("#define SHKY_MAGIC"):helper.index("STATIC UINT64")]
spmi += helper[helper.index("STATIC INT32\nSpmiWait"):helper.index("EFI_STATUS\nEFIAPI\nefi_main")]
portable = """/* SPMI routines adapted from EZHY-011 hyperos/HyperOsReset.c.
   Only the boot-selection mailbox is needed. Use standard firmware reset. */
""" + spmi + """
STATIC EFI_STATUS
RunNativeHyperOs (VOID)
{
  if (ShengSetSdam2Magic () != 0) {
    return EFI_DEVICE_ERROR;
  }
  gRT->ResetSystem (EfiResetCold, EFI_SUCCESS, 0, NULL);
  return EFI_DEVICE_ERROR;
}
"""
# The source helper also contains older reboot-reason logic. The stock reset
# service owns reset semantics here; leave reset-reason and debug state to it.
portable = portable[:portable.index("STATIC INT32\nShengSetPmicRebootNormal")] + portable[portable.index("STATIC INT32\nShengSetSdam2Magic"):]
for macro in ("SDAM0_PPID", "SDAM0_REBOOT_CELL", "SDAM0_REBOOT_MASK"):
    portable = "\n".join(line for line in portable.split("\n") if not line.startswith(f"#define {macro} "))
(lib / "NativeHyperOs.h").write_text(portable)
def replace_once(path, before, after):
    data = path.read_text()
    assert data.count(before) == 1, path
    path.write_text(data.replace(before, after))
replace_once(lib / "Internal.h", "  UniXNUActionTools\n", "  UniXNUActionTools,\n  UniXNUActionNativeHyperOs\n")
replace_once(lib / "Config.c", '    } else if (AsciiStrCmp (Action, "shutdown") == 0) {', '''    } else if (AsciiStrCmp (Action, "native-hyperos") == 0) {
      Entry->Action = UniXNUActionNativeHyperOs;
    } else if (AsciiStrCmp (Action, "shutdown") == 0) {''')
replace_once(lib / "Boot.c", '#include <Protocol/UniXNULoader.h>', '#include <Protocol/UniXNULoader.h>\n\n#include "NativeHyperOs.h"')
replace_once(lib / "Boot.c", "    case UniXNUActionShutdown:", "    case UniXNUActionNativeHyperOs:\n      return RunNativeHyperOs ();\n    case UniXNUActionShutdown:")
# Keep old menu layout and rendering byte-for-byte at the source level.
assert (lib / "Cards.h").read_bytes() == (output.parent / "cards/Cards.h").read_bytes()
(output / "NativeHyperOs.h").write_text(portable)
