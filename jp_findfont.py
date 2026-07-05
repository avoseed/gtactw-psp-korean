import struct, zlib
d = open('jp/GAME.PAK','rb').read()
cmap=open('cmap_full.bin','rb').read();recs=struct.unpack('<%dI'%(len(cmap)//4),cmap)
def cw(cp): return recs[cp&0x3fff]&0xff
asig=[cw(0x20+i) for i in range(24)]   # ascii width signature at record idx 0x20+
ksig=[cw(0x4160+i) for i in range(16)]
locs=[];p=0
while True:
    i=d.find(b'10SA',p)
    if i<0: break
    locs.append(i);p=i+4
print('scanning %d blocks...'%len(locs))
hits=0
for bi,i in enumerate(locs):
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if not (0<comp<50_000_000 and 100_000<dec<100_000_000): continue  # font is large
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    if len(out)<0x20000: continue
    # check width signature at record idx 0x20 (byte 4+0x20*4=0x84)
    try:
        match=all(out[4+(0x20+k)*4]==asig[k] for k in range(24))
        kmatch=all(out[4+(0x4160+k)*4]==ksig[k] for k in range(16))
    except IndexError: continue
    if match or kmatch:
        t,ng=struct.unpack_from('<HH',out,0)
        print('*** FONT: 10SA@0x%08x declen=%d type=%d ng=%d ascii_match=%s kanji_match=%s'%(i,len(out),t,ng,match,kmatch))
        open('jp_font.bin','wb').write(out)
        print('    saved jp_font.bin (%d bytes)'%len(out))
        # dump cp0x4160 record + glyph area
        recstart=4
        r=struct.unpack_from('<BBH',out,recstart+0x4160*4)
        gd=recstart+ng*4
        print('    cp0x4160 rec: w=%d fl=%d off=0x%x ; glyphdata start=0x%x'%(r[0],r[1],r[2],gd))
        print('    glyph@gd+off:',out[gd+r[2]:gd+r[2]+24].hex())
        hits+=1
        if hits>=2: break
print('done, hits=%d'%hits)
