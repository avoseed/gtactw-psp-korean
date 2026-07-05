import struct, zlib
d = open('jp/GAME.PAK','rb').read()
cmap=open('cmap_full.bin','rb').read()
# distinctive kanji record signature (cp 0x4160-0x4165 records)
sig=cmap[0x580:0x580+48]
print('searching for record signature:',sig[:16].hex(),'...')
locs=[];p=0
while True:
    i=d.find(b'10SA',p)
    if i<0: break
    locs.append(i);p=i+4
hits=0
for bi,i in enumerate(locs):
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if not (0<comp<50_000_000 and 1000<dec<100_000_000): continue
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    j=out.find(sig)
    if j>=0:
        print('*** FOUND records in 10SA@0x%08x declen=%d at file-offset 0x%x'%(i,len(out),j))
        # records for cp start at j - 0x580 (since sig is at cmap byte 0x580 = record 0x160)
        recbase=j-0x580
        print('   record base in file = 0x%x'%recbase)
        open('jp_fontfile.bin','wb').write(out)
        print('   saved jp_fontfile.bin (%d bytes)'%len(out))
        hits+=1
        if hits>=1: break
print('done hits=%d'%hits)
