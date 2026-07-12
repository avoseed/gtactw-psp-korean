# -*- coding: utf-8 -*-
"""타이틀폰트 그림자회피 narrow(G9) 피해자 교정 (2026-07-13).

배경: title_kr_patch는 각 라벨글자의 '직전 슬롯' 글자를 G9(좁게)로 페인트해 그림자 제거.
그 직전 슬롯에 고빈도 글자(로1415·의1026·서1022·장447 등)가 배정돼 라벨·다이얼로그 제목·
배너에서 작게 렌더 → 사용자 '폰트 크기 혼재' 지적. narrow 부담을 저빈도 글자로 이전.

기법: narrow슬롯(=라벨직전)의 고빈도 글자를, 라벨 비인접·비라벨 슬롯의 저빈도 글자와 코드 스왑.
스왑 후 고빈도글자=풀사이즈(G11), 저빈도글자=narrow(작아도 안보임). 라벨 그림자 여전히 차단.
사용: py swap_narrow_hifreq.py  (kr_assign 갱신) → title_kr_patch → repack
"""
import os, sys, io, json, struct, re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
os.environ.setdefault('KR_FONT','dalmoori')
from nds_full_kr import glyph_cols, font_base, BIAS
from collections import Counter

ROM='gtactw_jp_KR_149on.nds'
TCB=0x7a3200; C0=0x4023; N=604
LABELCHARS=set('멀티플레이어연락처브리핑옵션통계이메일켬끔차고게호스트배저정보네트워크선택무선')
FREQ_MIN=50   # 이 빈도 이상 narrow 피해자만 교정

raw=bytearray(open(ROM,'rb').read())
fa=font_base(raw); cmapbase=fa+BIAS
def trec(s): return struct.unpack_from('<BBH',raw,TCB+s*4)
def mrec(i): return struct.unpack_from('<BBH',raw,cmapbase+i*4)
assign=json.load(open('kr_assign.json',encoding='utf-8'))
tr=json.load(open('translations.json',encoding='utf-8'))
freq=Counter()
for d in tr.values():
    for v in d.values():
        for c in re.sub(r'<[0-9a-fA-F]+>','',v): freq[c]+=1

slots={}
for ch,c in assign.items():
    s=c-C0
    if 0<=s<N and 0xAC00<=ord(ch)<=0xD7A3: slots[s]=ch
label_slots=set(s for s,c in slots.items() if c in LABELCHARS)
narrow_slots=set(s for s in slots if (s+1) in label_slots)

# 교정 대상: narrow슬롯의 고빈도 글자
victims=sorted([(freq[slots[s]],s,slots[s]) for s in narrow_slots if freq[slots[s]]>=FREQ_MIN],reverse=True)

# 파트너 풀: 비라벨·비narrow·비라벨직전 슬롯의 저빈도 글자
#  파트너가 victim 슬롯(라벨직전)으로 가면 narrow됨 → 저빈도여야 안보임.
#  파트너 원슬롯은 라벨직전 아니어야(고빈도글자가 가서 안 좁아지게) + self 라벨 아님.
#  ★파트너 main-w10 필수: 안 그러면 고빈도 victim이 파트너 w9슬롯으로 가 본문 1px 좁아짐
#   (2026-07-13 재수정: w10 제약 없이는 title크기는 잡되 body-w9 회귀).
used_as_partner=set()
def partner_pool():
    pool=[]
    for s in slots:
        if s in narrow_slots or s in label_slots: continue
        if (s+1) in label_slots: continue   # 라벨직전이면 스왑후 고빈도가 narrow됨→금지
        ch=slots[s]
        if ch in LABELCHARS: continue
        if mrec(assign[ch]&0x3fff)[0]!=10: continue   # main-w10만(victim의 body폭 보존)
        pool.append((freq[ch],s,ch))
    pool.sort()   # 저빈도 우선
    return pool

pairs=[]
pool=partner_pool()
pi=0
for fq,vs,vch in victims:
    # 다음 저빈도 파트너
    while pi<len(pool) and (pool[pi][1] in used_as_partner or pool[pi][2] in {p[2] for p in pairs}):
        pi+=1
    if pi>=len(pool): print('파트너 소진, 중단'); break
    pfq,ps,pch=pool[pi]; pi+=1
    used_as_partner.add(ps)
    # 스왑
    assign[vch],assign[pch]=assign[pch],assign[vch]
    pairs.append((vch,fq,pch,pfq,vs,ps))

json.dump(assign,open('kr_assign.json','w',encoding='utf-8'),ensure_ascii=False)
print('narrow 피해자 %d개 교정(고빈도→풀사이즈):'%len(pairs))
for vch,fq,pch,pfq,vs,ps in pairs:
    print('  %s(빈도%d, s%d) ↔ %s(빈도%d, s%d)'%(vch,fq,vs,pch,pfq,ps))

# 메인폰트 재페인트(스왑된 글자쌍만, w-1 규약)
painted_offs=set()
for ch,code in assign.items():
    idx=code&0x3fff; w,fl,off=mrec(idx)
    if 0<w and off>0: painted_offs.add(off)
touched=set()
for vch,_,pch,_,_,_ in pairs: touched.add(vch); touched.add(pch)
for ch in touched:
    idx=assign[ch]&0x3fff; w,fl,off=mrec(idx)
    uw=max(1,w-1); cols=glyph_cols(ch,uw)
    for x in range(w):
        raw[cmapbase+off+x]=(cols[x] if x<len(cols) and x<uw else 0)
    if (off+w) not in painted_offs: raw[cmapbase+off+w]=0
open(ROM,'wb').write(bytes(raw))
print('메인폰트 %d글자 재페인트 완료 → %s'%(len(touched),ROM))
