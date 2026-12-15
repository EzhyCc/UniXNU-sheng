from pathlib import Path
import struct, sys, hashlib, zlib
for f in sys.argv[1:]:
    b=Path(f).read_bytes()
    if b[:8]!=b'ANDROID!':
        print(f, 'not boot'); continue
    k=struct.unpack_from('<I',b,8)[0]
    rd=struct.unpack_from('<I',b,12)[0]
    ver=struct.unpack_from('<I',b,40)[0]
    page=struct.unpack_from('<I',b,36)[0]
    print(f'{f}: {len(b)} bytes, v{ver}, kernel={k}, ramdisk={rd}, page={page}, sha256={hashlib.sha256(b).hexdigest()}')
    if ver==0:
        start=page+((k+page-1)//page)*page
        r=b[start:start+rd]
        print('  ramdisk head',r[:16].hex())
        try:
            d=zlib.decompressobj(31).decompress(r[:256*1024], 10*1024*1024)
            print('  ramdisk gzip head', d[:32])
        except Exception as e: pass
    print('  first 64',b[:64].hex())
