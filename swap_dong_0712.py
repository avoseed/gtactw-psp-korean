# -*- coding: utf-8 -*-
"""'동' 타이틀 슬롯 스왑 (2026-07-12): 사망(체포) 화면 "이동" 힌트에서 '동' 왼쪽 유령파편.

원인: '동' slot234의 직전 slot233=미배정 w15. w15 할당 28B < stride15 창 30B 겹침으로
그 창 tail(hi col13-14) = '동'의 col3-4 lo 바이트 → 해당 UI 렌더러의 그림자 패스가
'동' 왼쪽에 파편으로 표출(바이트 대조 확정). 좁힘(G9+여백5)은 통계 등 '동' 전반 열화라
기각 → 조건 만족(w16 & prev w16) 희귀글자와 코드 스왑. 텍스트 재인코딩은 repack이 수행.

사용: py swap_dong_0712.py  (kr_assign.json 갱신 + 정본 메인폰트 두 슬롯 재페인트)
이후: py title_kr_patch.py 정본 && py repack_expand_final.py --apply
"""
import os, struct, json, io, sys, re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
os.environ.setdefault('KR_FONT','dalmoori')
from nds_full_kr import glyph_cols, font_base, BIAS

ROM='gtactw_jp_KR_149on.nds'
TCB=0x7a3200; C0=0x4023; N=604
raw=bytearray(open(ROM,'rb').read())
fa=font_base(raw); cmapbase=fa+BIAS
def trec(s): return struct.unpack_from('<BBH',raw,TCB+s*4)
def mrec(i): return struct.unpack_from('<BBH',raw,cmapbase+i*4)

assign=json.load(open('kr_assign.json',encoding='utf-8'))
tr=json.load(open('translations.json',encoding='utf-8'))

# 파트너 후보: 타이틀범위 배정글자, self w16 & prev w16(파편 무풍지대), 번역 빈도 최저, 라벨/사망UI 미등장
from collections import Counter
freq=Counter()
clean=lambda t: re.sub(r'<[0-9a-fA-F]{2,4}>','',t)
for ji,d in tr.items():
    for v in d.values():
        for c in clean(v): freq[c]+=1
EXCLUDE=set('멀티플레이어연락처라디오브리핑옵션통계이메일지도켬끔차고게임호스트주의'
            '사망체포저장중이동선택계속하려면게임을불러오거나새로시작하세요슬롯빈')
cands=[]
for ch,code in assign.items():
    s=code-C0
    if not(0<s<N-1) or not(0xAC00<=ord(ch)<=0xD7A3) or ch in EXCLUDE: continue
    if trec(s)[0]>=16 and trec(s-1)[0]>=16 and trec(s+1)[0]>=16:
        cands.append((freq.get(ch,0),ch,s))
cands.sort()
fq,P,ps=cands[0]
dslot=assign['동']-C0
print("파트너: %r (slot%d, 빈도%d) ↔ '동'(slot%d)"%(P,ps,fq,dslot))

# 1) kr_assign 스왑
assign['동'],assign[P]=assign[P],assign['동']
json.dump(assign,open('kr_assign.json','w',encoding='utf-8'),ensure_ascii=False)

# 2) 메인폰트 두 슬롯 재페인트 (add_glyphs w-1 방식)
painted_offs=set()
for ch,code in assign.items():
    idx=code&0x3fff; w,fl,off=mrec(idx)
    if 0<w and off>0: painted_offs.add(off)
for ch in ('동',P):
    idx=assign[ch]&0x3fff; w,fl,off=mrec(idx)
    uw=max(1,w-1); cols=glyph_cols(ch,uw)
    for x in range(w):
        raw[cmapbase+off+x]=(cols[x] if x<len(cols) and x<uw else 0)
    if (off+w) not in painted_offs: raw[cmapbase+off+w]=0
    print('메인폰트 %r → idx %d 재페인트'%(ch,idx))
open(ROM,'wb').write(bytes(raw))
print('저장:',ROM,'(이후 title_kr_patch + repack 필요)')
