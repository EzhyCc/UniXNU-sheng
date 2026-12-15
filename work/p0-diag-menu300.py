import pathlib,subprocess,sys,shutil,struct
p=pathlib.Path('/root/sheng/p0-work/reader')
src=p/'payload.img'
fat=p/'menu300.fat'
shutil.copyfile(src,fat)
cfg=subprocess.check_output(['mtype','-i',fat,'::/EFI/UniXNU/p0diag.toml'])
assert cfg.count(b'timeout = 2')==2
cfg=cfg.replace(b'timeout = 2',b'timeout = 300')
(p/'menu300.toml').write_bytes(cfg)
subprocess.run(['mcopy','-o','-i',fat,p/'menu300.toml','::/EFI/UniXNU/p0diag.toml'],check=True)
sys.path.insert(0,'/root/sheng/UniXNU/scripts')
from unixnu import ramdisk
ramdisk.encode(fat,p/'menu300.rd','/root/sheng/p0-work/uefi')
subprocess.run(['python3','/root/sheng/UniXNU/local-tools/make-bootimg-v4.py',p/'diag-v0.img','/root/sheng/p0-work/uefi/Resources/Scripts/mkbootimg.py',p/'menu300.img',p/'menu300.rd'],check=True)
ramdisk.decode(p/'menu300.rd',p/'verify300.fat')
assert (p/'verify300.fat').read_bytes()==fat.read_bytes()
assert subprocess.check_output(['mtype','-i',p/'verify300.fat','::/EFI/UniXNU/p0diag.toml'])==cfg

