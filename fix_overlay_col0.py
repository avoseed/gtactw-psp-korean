# -*- coding: utf-8 -*-
"""사망/미션 배너 오버레이 글자 col0-공백화 (2026-07-13).

배경: c149 사망/미션 결과 배너(nds69~78: 미션 실패/성공/취소/종료, 저장 중 등)는
메인폰트 **시프트 렌더(col0 스킵)**로 그려진다(인수인계 §19추가2). 메인폰트 한글은
col0 공백이어야 온전히 렌더되는데, swap_w9/swap_narrow repaint가 col0-시프트 edge-guard를
빠뜨려 배너용 글자에 col0 잉크가 남음 → 시프트 렌더가 왼쪽 획을 잘라 '미션 성공'이 심각히 깨짐.

해법: 배너에 쓰이는 한글을 우측 1px 시프트(col0 공백)로 재페인트. 정본 in-place.
★파이프라인에서 swap 계열 실행 후 반드시 이 스크립트 실행(안 그러면 재발).
사용: py fix_overlay_col0.py [정본rom]  (기본 gtactw_jp_KR_149on.nds)
"""
import sys, io, json, struct, os
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nds_full_kr import font_base, BIAS

# 배너/오버레이(c149 nds69~78) 한글 전부
OVERLAY_CHARS=set('미션실패성공취소종료저장중자동')

def main():
    rom=sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR_149on.nds'
    raw=bytearray(open(rom,'rb').read())
    fa=font_base(raw); cb=fa+BIAS
    a=json.load(open('kr_assign.json',encoding='utf-8'))
    def mrec(i): return struct.unpack_from('<BBH',raw,cb+i*4)
    fixed=[]; noroom=[]
    for ch in OVERLAY_CHARS:
        if ch not in a: continue
        idx=a[ch]&0x3fff; w,fl,off=mrec(idx)
        if w<=0 or off<=0: continue
        cols=[raw[cb+off+x] for x in range(w)]
        if cols[0]==0: continue          # 이미 col0 공백
        if cols[w-1]!=0: noroom.append(ch); continue  # 시프트 공간 없음
        new=[0]+cols[:w-1]
        for x in range(w): raw[cb+off+x]=new[x]
        fixed.append(ch)
    open(rom,'wb').write(bytes(raw))
    print('오버레이 col0-공백 시프트: %s (불가 %s) → %s'%(''.join(fixed),''.join(noroom),rom))

if __name__=='__main__':
    main()
