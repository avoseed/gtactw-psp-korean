import struct, zlib
d = open('jp/GAME.PAK','rb').read()
locs=[];p=0
while True:
    i=d.find(b'10SA',p)
    if i<0: break
    locs.append(i);p=i+4
print('scanning %d blocks for font headers...'%len(locs))
cands=[]
for i in locs:
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if not (0<comp<50_000_000 and 5000<dec<100_000_000): continue
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    if len(out)<8: continue
    t,ng=struct.unpack_from('<HH',out,0)
    if t in (1,2,3,5) and 100<=ng<=20000:
        # check records plausible: widths 0-20, offsets increasing
        try:
            ws=[out[4+k*4] for k in range(min(ng,200))]
            offs=[struct.unpack_from('<H',out,4+k*4+2)[0] for k in range(min(ng,200))]
        except IndexError: continue
        wok=all(0<=x<=20 for x in ws[:100])
        oinc=all(offs[k+1]>=offs[k] for k in range(min(50,len(offs)-1)))
        recend=4+ng*4
        if wok and recend<len(out):
            cands.append((i,len(out),t,ng,ws[:10],offs[:6]))
print('font candidates: %d'%len(cands))
for i,ln,t,ng,ws,offs in cands[:20]:
    print('  10SA@0x%08x declen=%d type=%d ng=%d w[:10]=%s off[:6]=%s'%(i,ln,t,ng,ws,['0x%x'%o for o in offs]))
# save the largest ng candidate (likely the big CJK font)
if cands:
    best=max(cands,key=lambda c:c[3])
    i=best[0];comp=struct.unpack_from('<I',d,i+4)[0]
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
    open('jp_font.bin','wb').write(out)
    print('saved largest-ng font -> jp_font.bin (10SA@0x%x ng=%d)'%(i,best[3]))
