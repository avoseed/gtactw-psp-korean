import struct
wad=open('jp/ROM.WAD','rb').read()
print('WAD size',len(wad))
cands=[]
# scan for font headers: type in {1,2,3}, ng plausible, records {w,fl,off} valid
i=0; N=len(wad)
step=2
for i in range(0,N-0x10000,4):
    t=struct.unpack_from('<H',wad,i)[0]
    if t not in (1,2,3): continue
    ng=struct.unpack_from('<H',wad,i+2)[0]
    if not (300<=ng<=8000): continue
    # check first 80 records: w 0-16, offsets nondecreasing starting 0
    try:
        recs=[struct.unpack_from('<BBH',wad,i+4+k*4) for k in range(80)]
    except struct.error: continue
    ws=[r[0] for r in recs]; offs=[r[2] for r in recs]
    if not all(0<=w<=16 for w in ws): continue
    if offs[0]!=0: continue
    if not all(offs[k+1]>=offs[k] for k in range(79)): continue
    # offset deltas should roughly equal previous width (packed glyphs)
    okdelta=sum(1 for k in range(79) if abs((offs[k+1]-offs[k])-ws[k])<=2)
    if okdelta<60: continue
    cands.append((i,t,ng,ws[:10],offs[:6]))
print('font candidates in ROM.WAD:',len(cands))
for i,t,ng,ws,offs in cands[:20]:
    print('  @0x%08x type=%d ng=%d w=%s off=%s'%(i,t,ng,ws,['0x%x'%o for o in offs]))
