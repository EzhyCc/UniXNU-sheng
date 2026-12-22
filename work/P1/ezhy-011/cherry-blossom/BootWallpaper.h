#include "BootWallpaperPixels.h"

static void
PaintBootWallpaper (const SHARKY_FB *Fb)
{
  sharky_u32 Palette[256];
  for (unsigned Index = 0; Index < 256; ++Index) {
    Palette[Index] = SharkyPackHex (Fb->Format, WallpaperPalette[Index]);
  }

  for (sharky_u32 Y = 0; Y < Fb->Height; ++Y) {
    const unsigned char *Source = WallpaperPixels[Y * 508u / Fb->Height];
    sharky_u32 *Row = Fb->Pixels + (sharky_usize)Y * Fb->Stride;
    for (sharky_u32 X = 0; X < Fb->Width; ++X) {
      Row[X] = Palette[Source[X * 762u / Fb->Width]];
    }
  }
}
