import struct, json, os
BASE=r"E:\claude session"
ISO=os.path.join(BASE,"Grand Theft Auto - Chinatown Wars (Japan).iso")
WAD=0x18f80000; TOC_ISO=0x183b8000
JP=json.load(open(os.path.join(BASE,"gxt_JP.json"),encoding="utf-8"))
tr=json.load(open(os.path.join(BASE,"translations.json"),encoding="utf-8"))
toc0=open(os.path.join(BASE,"jp","ROM.TOC"),"rb").read()
recs0=[struct.unpack_from("<III",toc0,i*12) for i in range(len(toc0)//12)]
off2idx={o:i for i,(h,o,s) in enumerate(recs0)}
f=open(ISO,"rb"); f.seek(TOC_ISO); toc=f.read(len(toc0))
recs=[struct.unpack_from("<III",toc,i*12) for i in range(len(toc)//12)]
ok=0; bad=[]
for ci_s in sorted(tr.keys(), key=lambda x:int(x)):
    ci=int(ci_s); idx=off2idx[JP[ci]['off']]
    h,o,sz=recs[idx]
    f.seek(WAD+o); data=f.read(sz)
    if data[:6]!=b'DS_GXT': bad.append((ci,'no hdr')); continue
    nstr=struct.unpack_from('<H',data,6)[0]
    if nstr!=JP[ci]['nstr']: bad.append((ci,f'nstr {nstr}!={JP[ci]["nstr"]}')); continue
    pos=8; over=False
    for si in range(nstr):
        if pos+2>len(data): over=True; break
        ln=struct.unpack_from('<H',data,pos)[0]; pos+=2
        if pos+ln*2>len(data): over=True; break
        pos+=ln*2
    if over: bad.append((ci,'overrun')); continue
    ok+=1
print(f"containers verified: {ok}/{len(tr)} OK")
print("PROBLEMS:", bad if bad else "NONE - ALL INTACT")
# relocation range vs limit
maxend=max(o+s for h,o,s in recs)
print("max WAD end used: %#x / limit 0x6738000  (%s)"%(maxend, "OK" if maxend<=0x6738000 else "EXCEEDED"))
