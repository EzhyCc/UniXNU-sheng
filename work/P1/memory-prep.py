from pathlib import Path
root=Path("/root/sheng/UniXNU")
hits=list(root.glob("out/feeds/**/native-4k-bootstrap-capacity.patch"))
print([str(x) for x in hits][:10])
p=Path("/root/sheng/p0-work/reader/r23.dtb")
import struct
b=p.read_bytes()
v=struct.unpack_from(">10I",b)
print("dtb",v[:4])
