# -*- coding: utf-8 -*-
"""한 컨테이너의 전 문자열(현재 유효본=nds오버라이드>정본)을 덤프. 추가 간결화용."""
import struct, json, io, sys, re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
ji=sys.argv[1]
cmap=json.load(open('nds_container_map.json'))
tr=json.load(open('translations.json',encoding='utf-8'))
try: tr_nds=json.load(open('translations_nds.json',encoding='utf-8'))
except: tr_nds={}
raw=open('gtactw_jp.nds','rb').read()
allc=[]; pos=0
while True:
    i=raw.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    n=struct.unpack_from('<H',raw,i+6)[0]
    if 0<n<=4000: allc.append(i)
allc=sorted(set(allc))
def cap(off):
    j=allc.index(off); return (allc[j+1]-off) if j+1<len(allc) else 0x400
TOK=re.compile(r'<([0-9a-fA-F]{2,4})>')
def enc_len(v):
    n=0;i=0
    while i<len(v):
        m=TOK.match(v,i)
        if m:n+=1;i=m.end()
        else:n+=1;i+=1
    return n
info=cmap[ji]; off=int(info['nds_off']); nstr=int(info['nstr']); sm=info.get('strmap') or {}
p=off+8
def eff(jsi):
    if ji in tr_nds and str(jsi) in tr_nds[ji]: return tr_nds[ji][str(jsi)]
    return tr[ji].get(str(jsi),'')
out={}
tot=8
seen=set()
for si in range(nstr):
    jsi=str(sm.get(str(si),si))
    t=eff(jsi)
    ln=enc_len(t) if t.strip() else 0
    tot+=2+2*(ln if t.strip() else 0)
    if t.strip() and jsi not in seen:
        seen.add(jsi); out[jsi]=[enc_len(t),t]
c=cap(off)
result={'over':tot-c,'cap':c,'strings':[[jsi,ln,t] for jsi,(ln,t) in sorted(out.items(),key=lambda x:-x[1][0])]}
json.dump(result,open('scratchpad_review/c%s_full.json'%ji,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('c%s: over=%d cap=%d, %d개 한글문자열 (c%s_full.json)'%(ji,tot-c,c,len(out),ji))
