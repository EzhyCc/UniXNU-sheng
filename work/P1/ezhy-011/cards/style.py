from pathlib import Path
p=Path(__file__).parent/'SharkyBootMenu.h'
s=p.read_text()
for a,b in {'Width >= Height && PrimaryCount >= 2u':'Width >= Height && PrimaryCount >= 3u','0x0A0D13u':'0x203B70u','0x151C2Bu':'0x3865BDu','0x4D9BFFu':'0xFFAC65u','0x10141Eu':'0x284982u','0x212938u':'0x577CC3u','0x8C98AEu':'0xE4EFFFu','0x121824u':'0x315493u','0x243044u':'0x638ACEu','0x9AA8BEu':'0xEDF4FFu','0x9BB0CEu':'0xE2EDFFu'}.items():s=s.replace(a,b)
p.write_text(s)