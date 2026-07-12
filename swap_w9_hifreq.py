# -*- coding: utf-8 -*-
"""고빈도 w9 슬롯 6자 스왑 (2026-07-13): 가어거그도들.

배경: 메인폰트 advance 9px 슬롯(타이틀 유효범위 'extra' 슬롯)에 최고빈도 음절이
배정돼 본문 출현의 10.5%가 자간 1px 좁게 렌더(폰트 크기 들쭉 체감의 파이프라인 요인).
해법: 본문 저빈도 + 타이틀 w16 무풍지대(self/prev/next w16) 파트너와 코드 스왑.
스왑 후: py title_kr_patch.py 정본 && py repack_expand_final.py --apply [--with149]

사용: py swap_w9_hifreq.py  (kr_assign 갱신 + 정본 메인폰트 재페인트)
"""
import os, struct, json, io, sys, re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
os.environ.setdefault('KR_FONT','dalmoori')
from nds_full_kr import glyph_cols, font_base, BIAS

ROM='gtactw_jp_KR_149on.nds'
TCB=0x7a3200; C0=0x4023; N=604
TARGETS=list('가어거그도들')
raw=bytearray(open(ROM,'rb').read())
fa=font_base(raw); cmapbase=fa+BIAS
def trec(s): return struct.unpack_from('<BBH',raw,TCB+s*4)
def mrec(i): return struct.unpack_from('<BBH',raw,cmapbase+i*4)

assign=json.load(open('kr_assign.json',encoding='utf-8'))
tr=json.load(open('translations.json',encoding='utf-8'))

from collections import Counter
freq=Counter()
clean=lambda t: re.sub(r'<[0-9a-fA-F]{2,4}>','',t)
for ji,d in tr.items():
    for v in d.values():
        for c in clean(v): freq[c]+=1

# 라벨/UI 실표시 글자 + 스왑 대상 자체 제외
EXCLUDE=set('멀티플레이어연락처브리핑옵션통계이메일지도기록켬끔차고게임호스트주의'
            '사망체포저장중이동선택계속하려면을불러오거나새로시작하세요슬롯빈'
            '배저정보네트워크무선버전사용자친구코드확인예아니오'
            '기지방어서바이버구역쟁탈전레이스밴')|set(TARGETS)

# 대상 검증: 현재 메인 w==9 인지
for ch in TARGETS:
    idx=assign[ch]&0x3fff
    assert mrec(idx)[0]==9, '%s main w=%d (스왑 불필요?)'%(ch,mrec(idx)[0])

# 파트너 후보: 메인 w10 + 타이틀 self/prev/next w16 + 저빈도
cands=[]
for ch,code in assign.items():
    s=code-C0
    if not(0<s<N-1) or not(0xAC00<=ord(ch)<=0xD7A3) or ch in EXCLUDE: continue
    if mrec(code&0x3fff)[0]!=10: continue
    if trec(s)[0]>=16 and trec(s-1)[0]>=16 and trec(s+1)[0]>=16:
        cands.append((freq.get(ch,0),ch,s))
cands.sort()
assert len(cands)>=len(TARGETS), 'candidates %d < %d'%(len(cands),len(TARGETS))

pairs=[]
for k,ch in enumerate(TARGETS):
    fq,P,ps=cands[k]
    pairs.append((ch,P,fq))
    assign[ch],assign[P]=assign[P],assign[ch]
print('스왑쌍:', ', '.join('%s↔%s(빈도%d)'%t for t in pairs))
json.dump(assign,open('kr_assign.json','w',encoding='utf-8'),ensure_ascii=False)

# 메인폰트 재페인트 (w-1 규약 + 이웃 제로화)
painted_offs=set()
for ch,code in assign.items():
    idx=code&0x3fff; w,fl,off=mrec(idx)
    if 0<w and off>0: painted_offs.add(off)
n=0
for ch,P,_ in pairs:
    for c in (ch,P):
        idx=assign[c]&0x3fff; w,fl,off=mrec(idx)
        uw=max(1,w-1); cols=glyph_cols(c,uw)
        for x in range(w):
            raw[cmapbase+off+x]=(cols[x] if x<len(cols) and x<uw else 0)
        if (off+w) not in painted_offs: raw[cmapbase+off+w]=0
        n+=1
        print('  메인 %r → idx %d(w=%d) 재페인트'%(c,idx,w))
open(ROM,'wb').write(bytes(raw))
print('저장:',ROM,'(%d슬롯) — 이후 title_kr_patch + repack 필요'%n)
