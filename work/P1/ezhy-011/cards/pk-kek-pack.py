from pathlib import Path
import gzip, hashlib, struct, zlib
base=Path(__file__).resolve().parent
out=base/'pk-kek'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def unpack(data):
    assert data[:8]==b'ANDROID!'
    length, ramdisk = struct.unpack_from('<II',data,8)
    assert ramdisk==0 and struct.unpack_from('<I',data,40)[0]==4
    assert struct.unpack_from('<I',data,1580)[0]==0
    stream=zlib.decompressobj(31)
    raw=stream.decompress(data[4096:4096+length])
    assert stream.eof and len(raw)==struct.unpack_from('<Q',raw,16)[0]
    return raw,stream.unused_data
original=(base/'auth/ezhy-011-378121b26b69-offline.img').read_bytes()
assert sha(original)=='378121b26b6923077d4ad5f3b3591038a774de08c53c2da0c51f27bbdd4c3a99'
raw,dtb=unpack(original)
assert raw[3146064:3146072]==b'UNXNFAT1'
fd=(out/'SILICIUM_UEFI.fd').read_bytes()
assert len(fd)==3145728 and fd!=raw[336:3146064]
payload=raw[:336]+fd+raw[3146064:]
body=gzip.compress(payload,mtime=0)+dtb
image=bytearray(original[:4096]+body+bytes(-len(body)%4096))
struct.pack_into('<I',image,8,len(body))
assert len(image)<=184549376 and unpack(image)==(payload,dtb)
digest=sha(image)
dest=out/('ezhy-011-pk-kek-'+digest[:12]+'.img')
if not dest.exists():
    dest.write_bytes(image)
assert dest.read_bytes()==image
print(dest.name,len(image),digest,'FD',sha(fd),'payload',sha(raw[3146064:]))