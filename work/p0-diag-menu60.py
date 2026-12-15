import pathlib,subprocess,sys,shutil,struct
p=pathlib.Path('/root/sheng/p0-work/reader')
src=p/'payload.img'
fat=p/'menu60.fat'
shutil.copyfile(src,fat)
cfg=subprocess.check_output(['mtype','-i',fat,'::/EFI/UniXNU/p0diag.toml'])
assert cfg.count(b'timeout = 2')==2
cfg=cfg.replace(b'timeout = 2',b'timeout = 60')
(p/'menu60.toml').write_bytes(cfg)
subprocess.run(['mcopy','-o','-i',fat,p/'menu60.toml','::/EFI/UniXNU/p0diag.toml'],check=True)
sys.path.insert(0,'/root/sheng/UniXNU/scripts')
from unixnu import ramdisk
ramdisk.encode(fat,p/'menu60.rd','/root/sheng/p0-work/uefi')
subprocess.run(['python3','/root/sheng/UniXNU/local-tools/make-bootimg-v4.py',p/'diag-v0.img','/root/sheng/p0-work/uefi/Resources/Scripts/mkbootimg.py',p/'menu60.img',p/'menu60.rd'],check=True)
ramdisk.decode(p/'menu60.rd',p/'verify60.fat')
assert (p/'verify60.fat').read_bytes()==fat.read_bytes()
assert subprocess.check_output(['mtype','-i',p/'verify60.fat','::/EFI/UniXNU/p0diag.toml'])==cfg
