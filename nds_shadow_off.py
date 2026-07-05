#!/usr/bin/env python3
"""드롭섀도 영구 제거: 텍스트 섀도 팔레트(OBJ pal bank14)의 색(index4~15)을 전부 검게.
게임은 대사/UI 글자를 메인(pal0)+그림자(pal14 @+1,+1)로 이중 렌더한다(§7-5d 확인).
pal14 색을 0으로 만들면 그림자 잉크가 검정→어두운 배경서 사실상 사라져 글자가 또렷해짐.
실기 검증: pal14 zero 시 대사 텍스트 노이즈(청록 그림자) 완전 제거 확인.
섀도 색(index4~15)은 전 화면 팔레트에 동일 시퀀스로 박혀 있어 sig로 일괄 패치.
사용: python nds_shadow_off.py [입력.nds]  (기본 gtactw_jp_KR.nds in-place)
"""
import sys
F=sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR.nds'
raw=bytearray(open(F,'rb').read())
# pal bank14 index4~15 (24B, LE) = 텍스트 섀도 색
SIG=bytes.fromhex('4a290a17c9162712a91688160a1b681a070ac609a6058505')
pos=0; n=0
while True:
    i=raw.find(SIG,pos)
    if i<0: break
    pos=i+len(SIG)
    for k in range(len(SIG)): raw[i+k]=0   # 섀도 색 -> 검정
    n+=1
open(F,'wb').write(raw)
print('shadow-off: zeroed %d text-shadow palette banks in %s'%(n,F))
