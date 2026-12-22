"""Convert the supplied wallpaper to indexed firmware pixels."""
from pathlib import Path
from PIL import Image, ImageOps

directory = Path(__file__).resolve().parent
width, height = 762, 508
with Image.open(directory / "background-source.png") as source:
    background = ImageOps.fit(source.convert("RGB"), (width, height), Image.Resampling.LANCZOS)

def smoothstep(value):
    value = min(1, max(0, value))
    return value * value * (3 - 2 * value)

# Darken only the central menu region, feathering into the wallpaper.
columns = [smoothstep((0.29 - abs(x / width - 0.5)) / 0.10) for x in range(width)]
rows = [
    smoothstep((y / height - 0.19) / 0.12) * smoothstep((0.86 - y / height) / 0.10)
    for y in range(height)
]
mask = Image.new("L", (width, height))
mask.putdata([round(135 * x * y) for y in rows for x in columns])
background = Image.composite(Image.new("RGB", background.size, (16, 13, 25)), background, mask)
indexed = background.quantize(colors=256)
palette = indexed.getpalette()
assert len(palette) == 768
with (directory / "BootWallpaperPixels.h").open("w", encoding="ascii") as output:
    output.write("static const sharky_u32 WallpaperPalette[256] = {\n")
    for offset in range(0, len(palette), 3):
        red, green, blue = palette[offset:offset + 3]
        output.write(f"  0x{red:02x}{green:02x}{blue:02x}u,\n")
    output.write(f"}};\nstatic const unsigned char WallpaperPixels[{height}][{width}] = {{\n")
    pixels = indexed.tobytes()
    for row in range(height):
        output.write("  {\n")
        for offset in range(row * width, (row + 1) * width, 32):
            chunk = pixels[offset:min(offset + 32, (row + 1) * width)]
            output.write("    " + ", ".join(str(value) for value in chunk) + ",\n")
        output.write("  },\n")
    output.write("};\n")
