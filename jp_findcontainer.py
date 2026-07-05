import struct
wad=open('jp/ROM.WAD','rb').read()
toc=open('jp/ROM.TOC','rb').read()
n=len(toc)//12
recs=[struct.unpack_from('<III',toc,i*12) for i in range(n)]
print('%d TOC files. scanning for nested containers (offset-table structure)...'%n)
conts=[]
for h,off,size in recs:
    if size<0x10000 or off+size>len(wad): continue
    first=struct.unpack_from('<I',wad,off)[0]
    if not (8<=first<size and first%4==0): continue
    ne=first//4
    if ne<10 or ne>20000: continue
    # read offsets, check monotonic and within size
    try: offs=[struct.unpack_from('<I',wad,off+i*4)[0] for i in range(ne)]
    except struct.error: continue
    if offs[0]!=first: continue
    mono=all(offs[i]<=offs[i+1] for i in range(ne-1))
    if not mono: continue
    if not (offs[-1]<=size): continue
    conts.append((off,size,ne))
print('nested containers found:',len(conts))
for off,size,ne in conts[:30]:
    print('  @0x%08x size=0x%x entries=%d'%(off,size,ne))
import json
json.dump(conts,open('containers.json','w'))
