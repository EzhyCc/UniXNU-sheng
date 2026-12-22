from pathlib import Path

lib = Path("UniXNU/package/UniXNUPkg/Library/UniXNULib")

def replace_once(file, old, new):
    path = lib / file
    source = path.read_text()
    assert source.count(old) == 1, (file, old)
    path.write_text(source.replace(old, new))

replace_once("Menu.c", '{"android","xnu","reset","shutdown"}',
             '{"xnu","android","reset","shutdown"}')
replace_once("Menu.c", 'Config->DefaultIndex == 0 ? "HyperOS" : "macOS"',
             'Config->DefaultIndex == 0 ? "macOS" : "HyperOS"')
replace_once("Cards.h", '"小米澎湃 OS","macOS"', '"macOS","小米澎湃 OS"')
replace_once("Cards.h", '"原厂平板系统","macOS 27.3  ·  UniXNU"',
             '"macOS 27.3  ·  UniXNU","原厂平板系统"')
replace_once("Cards.h", 'SharkyIconHyperOs,SharkyIconGeneric',
             'SharkyIconGeneric,SharkyIconHyperOs')
