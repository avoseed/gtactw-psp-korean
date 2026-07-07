# -*- coding: utf-8 -*-
"""텍스트 2차렌더(0x2000e84)를 '빈 렌더'로 만들어 글자 아래 '점' 완전제거.
2차렌더는 글리프를 16px 스프라이트의 하단 절반(r5+r6)에 다시 그림(원래 off+width=쓰레기).
글리프 읽기 ldrb r1,[fp] -> mov r1,#0 로 강제 => 모든 픽셀 off => 하단 절반을 0으로 클리어(점 없음).
자간 advance(반환 ip)는 유지 => 레이아웃 정상.
★2026-07-07 검증: ldrb r1,[fp],#1 패턴은 ARM9에 8쌍 있으나 'add fp,fp,r3'(off+width 전진=쓰레기)
는 0x4e84 함수 하나뿐 — 나머지 7개는 각 레이어의 정상 1차 렌더러(전부 nop시 튜토리얼 텍스트 소실 회귀 실증).
∴ 패치는 이 2곳만이 정답.
ARM9 무압축(파일오프 0x4000) 2바이트*2 직접패치. 재배치 불필요.
사용: python fix_dblrender.py [입력.nds]"""
import sys
F = sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR.nds'
raw=bytearray(open(F,'rb').read())
patches=[
  (0x4000+0xf10, bytes.fromhex('0110dbe4'), bytes.fromhex('0010a0e3')),  # ldrb r1,[fp],#1 -> mov r1,#0
  (0x4000+0xf30, bytes.fromhex('0110db04'), bytes.fromhex('0010a003')),  # ldrbeq r1,[fp],#1 -> moveq r1,#0
]
# 이전 fp=off 패치(0x4eec) 흔적 있으면 원복(무압축이니 원본과 동일해야 함)
fp=0x4000+0xeec
if raw[fp:fp+4]==bytes.fromhex('00f020e3'):
    raw[fp:fp+4]=bytes.fromhex('03b08be0'); print('reverted fp=off @0x%x'%fp)
done=0
for off,old,new in patches:
    if raw[off:off+4]==old: raw[off:off+4]=new; done+=1; print('blanked 2nd-render read @0x%x'%off)
    elif raw[off:off+4]==new: print('already blanked @0x%x'%off); done+=1
    else: print('UNEXPECTED @0x%x: %s'%(off,raw[off:off+4].hex()))
open(F,'wb').write(raw)
print('dblrender-blank: %d/2 patched (%s)'%(done,F))
