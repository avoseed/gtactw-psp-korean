# -*- coding: utf-8 -*-
"""16px 폰트용 ARM9 패치: 2차렌더(0x2000e84)가 글자 하단절반(off+width)을 깔끔히 읽게.
0x02000ee8 `subne r3,r3,#1`(flag0x200시 width-1) -> nop => r3=width => fp=off+width(=off+9).
=> 1차렌더=위8px(off), 2차렌더=아래8px(off+9). 16px 글자.
이전 실험패치(blank 0x4f10/0x4f30, fp=off 0x4eec) 있으면 원복.
ARM9 무압축(0x4000). 사용: python fix_16px.py [입력.nds]"""
import sys
F=sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR.nds'
raw=bytearray(open(F,'rb').read())
def setw(off,old,new,name):
    if raw[off:off+len(old)]==old: raw[off:off+len(old)]=new; print('%s @0x%x: patched'%(name,off))
    elif raw[off:off+len(new)]==new: print('%s @0x%x: already'%(name,off))
    else: print('%s @0x%x: UNEXPECTED %s'%(name,off,raw[off:off+len(old)].hex()))
# revert experiments
if raw[0x4f10:0x4f14]==bytes.fromhex('0010a0e3'): raw[0x4f10:0x4f14]=bytes.fromhex('0110dbe4'); print('reverted blank @0x4f10')
if raw[0x4f30:0x4f34]==bytes.fromhex('0010a003'): raw[0x4f30:0x4f34]=bytes.fromhex('0110db04'); print('reverted blank @0x4f30')
if raw[0x4eec:0x4ef0]==bytes.fromhex('00f020e3'): raw[0x4eec:0x4ef0]=bytes.fromhex('03b08be0'); print('reverted fp=off @0x4eec')
# 16px align patch: subne r3,r3,#1 -> nop
setw(0x4ee8, bytes.fromhex('01304312'), bytes.fromhex('00f020e3'), 'subne->nop')
open(F,'wb').write(raw)
print('16px-align done (%s)'%F)
