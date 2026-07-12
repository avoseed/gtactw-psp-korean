# -*- coding: utf-8 -*-
"""폰트 아틀라스에 미포함 글자 추가. 빈 width10 슬롯 배정 + kr_assign 갱신 + 정본 폰트 페인트.
main_font_kr_patch의 w-1 방식(회귀수정 일관). 사용: py add_glyphs.py <정본rom>"""
import os, struct, json, sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
os.environ.setdefault('KR_FONT','dalmoori')
from nds_full_kr import glyph_cols, font_base, BIAS

ROM=sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR_149on.nds'
raw=bytearray(open(ROM,'rb').read())
fa=font_base(raw); cmapbase=fa+BIAS
n_recs=struct.unpack_from('<H',raw,fa+2)[0]
def rec(idx): return struct.unpack_from('<BBH',raw,cmapbase+idx*4)

a=json.load(open('kr_assign.json',encoding='utf-8'))
assigned=set(v&0x3fff for v in a.values())

# 미포함 글자 재수집
tr=json.load(open('translations.json',encoding='utf-8'))
slot_ov=json.load(open('nds_slot_override.json',encoding='utf-8'))
def clean(t): return re.sub(r'<[0-9a-fA-F]{2,4}>','',t)
miss=[]
seen=set()
for src in (tr,slot_ov):
    for ji,d in src.items():
        for k,v in d.items():
            for c in clean(v):
                if c in ('\n',' ') or (0x21<=ord(c)<0x7f): continue
                if c in a or c in seen: continue
                seen.add(c); miss.append(c)
print('미포함 글자 %d개: %s'%(len(miss),''.join(miss)))

# 빈 width10 슬롯 (reserved 제외)
reserved=set(range(0,0x80)) | {0xff00&0x3fff, 0xff0c&0x3fff}
empty=[idx for idx in range(n_recs) if idx not in reserved and idx not in assigned and rec(idx)[0]==10]
print('빈 width10 슬롯: %d개 (need %d)'%(len(empty),len(miss)))
assert len(empty)>=len(miss),'슬롯 부족'

# 배정 + kr_assign 갱신
for k,ch in enumerate(miss): a[ch]=0x4000|empty[k]
json.dump(a,open('kr_assign.json','w',encoding='utf-8'),ensure_ascii=False)
print('kr_assign.json 갱신: %d → %d글자'%(len(a)-len(miss),len(a)))

# 정본 폰트에 40글자 글리프 페인트 (w-1 방식)
painted_offs=set()
for ch,code in a.items():
    idx=code&0x3fff; w,fl,off=rec(idx)
    if 0<w and off>0: painted_offs.add(off)
kp=0
for ch in miss:
    idx=a[ch]&0x3fff; w,fl,off=rec(idx)
    if w<=0 or off<=0: print('  [경고] %s idx=%d off=0'%(ch,idx)); continue
    uw=max(1,w-1)
    cols=glyph_cols(ch,uw)
    for x in range(w):
        raw[cmapbase+off+x]=(cols[x] if x<len(cols) and x<uw else 0)
    if (off+w) not in painted_offs:
        raw[cmapbase+off+w]=0
    kp+=1
open(ROM,'wb').write(bytes(raw))
print('폰트 페인트: %d글자 → %s'%(kp,ROM))
