from pathlib import Path
import runpy
import shutil
import sys

out = Path(__file__).resolve().parent
if len(sys.argv) == 1:
    runpy.run_path(str(out.parent / "macos-first/prepare-menu.py"))
    lib = Path("UniXNU/package/UniXNUPkg/Library/UniXNULib")
else:
    lib = Path(sys.argv[1])

path = lib / "SharkyBootMenu.h"
source = path.read_text()
anchor = "/* Full-screen render of the upgraded Hero"
assert source.count(anchor) == 1
source = source.replace(anchor, '#include "BootWallpaper.h"\n\n' + anchor)
fill = "  SharkyFillRectSolid (Fb, 0, 0, (sharky_i32)Fb->Width, (sharky_i32)Fb->Height, SHARKY_COL_CANVAS);"
assert source.count(fill) == 1
source = source.replace(fill, "  PaintBootWallpaper (Fb);")
source = source.replace("Fill canvas with solid matte obsidian", "Paint the boot wallpaper")
for clear in (
    "  SharkyFillRectSolid (Fb, R->X - 3, R->Y - 3, R->W + 6, R->H + 6, SHARKY_COL_CANVAS);\n",
    "  SharkyFillRectSolid (Fb, S->X, S->Y, S->W, S->H, SHARKY_COL_CANVAS);\n",
):
    assert clear in source
    source = source.replace(clear, "")
path.write_text(source)
for filename in ("BootWallpaper.h", "BootWallpaperPixels.h"):
    shutil.copyfile(out / filename, lib / filename)
