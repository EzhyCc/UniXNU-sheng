from pathlib import Path as P
p=P('SharkyBootMenu.h')
p.write_text(p.read_text().replace('0x5D697Eu','0xCEDFFFu').replace('0x6E7C94u','0xCDDEFFu'))
p=P('firmware.sh')
p.write_text((P('..')/p).read_text().replace('ezhy-011)','ezhy-011/cards)').replace('python3 "$out/patch.py"','python3 "$out/../patch.py"\npython3 "$out/adapt.py"').replace('JOBS=6','JOBS=12'))
p=P('pack.py')
p.write_text((P('..')/p).read_text().replace('timeout = 5','timeout = 15').replace('timeout=5','timeout=15'))