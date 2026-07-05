# -*- coding: utf-8 -*-
"""전 오버플로 컨테이너의 긴 문자열(간결화 대상)을 JSON으로 출력. 편집 참고용."""
import struct, json, io, sys, re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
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
def read_c(off,ns):
    strs=[]; p=off+8
    for i in range(ns):
        ln=struct.unpack_from('<H',raw,p)[0]; p+=2
        strs.append(list(struct.unpack_from('<%dH'%ln,raw,p))); p+=2*ln
    return strs
TOK=re.compile(r'<([0-9a-fA-F]{2,4})>')
def enc_len(v):
    n=0;i=0
    while i<len(v):
        m=TOK.match(v,i)
        if m:n+=1;i=m.end()
        else:n+=1;i+=1
    return n
def eff(ji,jsi,orig_len):
    if ji in tr_nds and str(jsi) in tr_nds[ji]: return tr_nds[ji][str(jsi)]
    return tr[ji].get(str(jsi),'')
out={}
for ji,info in cmap.items():
    if ji=='149': continue
    off=int(info['nds_off']); nstr=int(info['nstr']); sm=info.get('strmap') or {}
    orig=read_c(off,nstr)
    total=8; items={}
    for si in range(nstr):
        jsi=str(sm.get(str(si),si))
        t=eff(ji,jsi,len(orig[si]))
        ln=enc_len(t) if t.strip() else len(orig[si])
        total+=2+2*ln
        if t.strip() and jsi not in items: items[jsi]=(ln,t)
    c=cap(off)
    if total>c:
        over=total-c
        # 긴 문자열만(간결화 대상): ln>=25, 상위 몇 개
        longs=sorted(((ln,jsi,t) for jsi,(ln,t) in items.items()),reverse=True)
        out[ji]={'over':over,'cap':c,'strings':[[jsi,ln,t] for ln,jsi,t in longs if ln>=20][:12]}
json.dump(out,open('scratchpad_review/overflow_strings.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('wrote overflow_strings.json: %d컨테이너'%len(out))
for ji in sorted(out,key=lambda k:-out[k]['over']):
    print('  c%s over=%d 편집대상 %d개'%(ji,out[ji]['over'],len(out[ji]['strings'])))
