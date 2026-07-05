import struct
wad=open('jp/ROM.WAD','rb').read()
N=len(wad)
cands=[]
for i in range(0,N-0x8000,4):
    t=struct.unpack_from('<H',wad,i)[0]
    if t not in (1,2): continue
    ng=struct.unpack_from('<H',wad,i+2)[0]
    if not (500<=ng<=8000): continue
    try:
        recs=[struct.unpack_from('<BBH',wad,i+4+k*4) for k in range(120)]
    except struct.error: continue
    ws=[r[0] for r in recs]; offs=[r[2] for r in recs]
    # first glyphs should have width 1-16, offsets nondecreasing, delta ~= w-1 or w
    if not all(1<=w<=16 for w in ws[:40]): continue
    if not all(offs[k+1]>=offs[k] for k in range(119)): continue
    okd=sum(1 for k in range(119) if (offs[k+1]-offs[k]) in (ws[k]-1,ws[k],ws[k]+1))
    if okd<95: continue
    cands.append((i,t,ng,offs[0],ws[:8]))
print('JP font candidates:',len(cands))
for i,t,ng,o0,ws in cands[:20]:
    print('  @0x%08x type=%d ng=%d off0=0x%x w=%s'%(i,t,ng,o0,ws))
