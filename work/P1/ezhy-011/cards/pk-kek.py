from pathlib import Path

p = Path('UniXNU/package/UniXNUPkg/Library/UniXNULib/Menu.c')
s = p.read_text()
edits = {
    '#include <Guid/ImageAuthentication.h>': '#include <Guid/ImageAuthentication.h>\n#include <Guid/GlobalVariable.h>',
    'UEFI db / SHA-256': 'UEFI PK / KEK / SHA-256',
    'ShowDb (UNIXNU_UI *Ui)': 'ShowCertificateVariable (UNIXNU_UI *Ui, CHAR16 *Name, CONST CHAR8 *LabelName)',
    'GetVariable (L"db",&gEfiImageSecurityDatabaseGuid': 'GetVariable (Name,&gEfiGlobalVariableGuid',
    'DbPage (Ui,"db unavailable","GetVariable failed or size out of range");': 'DbPage (Ui,LabelName,"GetVariable failed or size out of range");',
    '"Certificate %u  /  db %u bytes",(UINT32)++Count,(UINT32)Size': '"%a certificate %u  /  %u bytes",LabelName,(UINT32)++Count,(UINT32)Size',
    'DbPage (Ui,"db read incomplete","No certificate or invalid signature list");': 'DbPage (Ui,LabelName,"Read incomplete: no certificate or invalid signature list");',
    '    ShowDb (Ui);': '    ShowCertificateVariable (Ui,L"PK","PK");\n    ShowCertificateVariable (Ui,L"KEK","KEK");',
}
for old, new in edits.items():
    expected = 2 if old.startswith('GetVariable (L"db"') else 1
    assert s.count(old) == expected, old
    s = s.replace(old, new)
p.write_text(s)
