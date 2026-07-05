# -*- coding: utf-8 -*-
"""NDS 간결본 작업 도구.
  dump <cid>  : 컨테이너의 문자열을 코드길이순으로 출력(간결화 대상 파악)
  fit  <cid>  : translations_nds.json 오버라이드 적용시 컨테이너가 맞는지 검증
  fitall      : 전 오버플로 컨테이너 적합성 일괄 검증
"""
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
    """유효 번역: nds오버라이드>정본>원문."""
    if ji in tr_nds and str(jsi) in tr_nds[ji]: return tr_nds[ji][str(jsi)],'nds'
    t=tr[ji].get(str(jsi),'')
    if t.strip(): return t,'full'
    return None,'orig'
def total_codes(ji):
    info=cmap[ji]; off=int(info['nds_off']); nstr=int(info['nstr']); sm=info.get('strmap') or {}
    orig=read_c(off,nstr)
    total=8
    for si in range(nstr):
        jsi=sm.get(str(si),si)
        t,src=eff(ji,jsi,len(orig[si]))
        ln=enc_len(t) if t is not None else len(orig[si])
        total+=2+2*ln
    return total,cap(off)

cmd=sys.argv[1] if len(sys.argv)>1 else 'fitall'
if cmd=='dump':
    ji=sys.argv[2]; info=cmap[ji]; off=int(info['nds_off']); nstr=int(info['nstr']); sm=info.get('strmap') or {}
    orig=read_c(off,nstr)
    tot,c=total_codes(ji)
    print('컨테이너 %s: cap=%d 현재needed=%d 초과=%d'%(ji,c,tot,max(0,tot-c)))
    items=[]
    for si in range(nstr):
        jsi=sm.get(str(si),si)
        t,src=eff(ji,jsi,len(orig[si]))
        if t: items.append((enc_len(t),jsi,src,t))
    items.sort(reverse=True)
    for ln,jsi,src,t in items[:40]:
        print('  json%s [%s len=%d] %r'%(jsi,src,ln,t))
elif cmd=='fit':
    ji=sys.argv[2]; tot,c=total_codes(ji)
    print('컨테이너 %s: needed=%d cap=%d %s (여유 %d)'%(ji,tot,c,'OK' if tot<=c else 'OVER',c-tot))
else:
    over=[]
    for ji in cmap:
        if ji=='149': continue
        tot,c=total_codes(ji)
        if tot>c: over.append((ji,tot-c))
    over.sort(key=lambda x:-x[1])
    if not over: print('전 컨테이너 OK (트림 없음)!')
    else:
        print('아직 초과 %d컨테이너:'%len(over))
        for ji,o in over: print('  c%s 초과 %d'%(ji,o))
        print('총 초과 %d코드'%sum(o for _,o in over))
