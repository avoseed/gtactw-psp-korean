# -*- coding: utf-8 -*-
"""텍스트 드롭섀도 색 교체(정확판). 세이브스테이트 파싱으로 확정:
그림자 = subOBJ 팔레트 뱅크12-15 균일색 0x6be2(청록/#10f8d0). 사진상 '흰 점'.
ROM 소스 = 0x6be2 연속런(무압축 팔레트). 이전 nds_shadow_off.py는 엉뚱한 4a29를 지워 무효였음.
사용: python fix_shadow_cyan.py [입력.nds] [target_hex]  기본 gtactw_jp_KR.nds, target=0000(검정)"""
import sys, struct
F = sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR.nds'
TARGET = int(sys.argv[2],16) if len(sys.argv)>2 else 0x0000
CYAN = 0x6be2
raw = bytearray(open(F,'rb').read())
cyanb = struct.pack('<H',CYAN); tgtb = struct.pack('<H',TARGET)
# find contiguous runs of >=8 CYAN u16 (the shadow palette fill), replace with TARGET
n=len(raw); i=0; patched=0; runs=0
while i < n-1:
    if raw[i:i+2]==cyanb:
        j=i
        while j<n-1 and raw[j:j+2]==cyanb: j+=2
        cnt=(j-i)//2
        if cnt>=8:
            for k in range(i,j,2): raw[k:k+2]=tgtb
            patched+=cnt; runs+=1
            print('run @0x%06x len=%d -> 0x%04x'%(i,cnt,TARGET))
        i=j
    else:
        i+=2
open(F,'wb').write(raw)
print('shadow-fix: %d cyan colors in %d run(s) -> 0x%04x  (%s)'%(patched,runs,TARGET,F))
