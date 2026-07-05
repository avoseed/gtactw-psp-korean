# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
raw=open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\frame_raw.bin","rb").read()
# GE 명령 = u32(LE), 상위바이트=cmd, 하위24비트=arg
CMD={0xA0:"TEXADDR0",0xA1:"TEXADDR1",0xA8:"TEXBUFW0",0xA9:"TEXBUFW1",
0xB0:"CLUTADDR",0xB1:"CLUTADDRUP",0xB2:"LOADCLUT",0xC4:"CLUTFMT",0x13:"TEXFMT",
0x1C:"TEXFLUSH",0xC2:"TEXMODE",0xC3:"TEXFMT?",0x18:"TEXSIZE0",0x1B:"TEXMAPMODE"}
# 전체 스트림을 u32로 훑어 텍스처/CLUT 관련 cmd 수집(순서대로 상태 추적)
state={}
events=[]
for off in range(0,len(raw)-4,4):
    w=struct.unpack_from("<I",raw,off)[0]
    cmd=w>>24; arg=w&0xffffff
    if cmd in CMD:
        events.append((off,cmd,arg))
from collections import Counter
print("텍스처/CLUT 관련 cmd 카운트:",Counter(CMD[c] for _,c,_ in events))
# TEXADDR0 + TEXBUFW0 조합으로 실제 텍스처주소 재구성
print("\nTEXADDR0/BUFW0/CLUT 시퀀스(처음 40):")
taddr=None;tbw=None;cfmt=None;caddr=None;tfmt=None;tsize=None
seen=set()
for off,cmd,arg in events:
    nm=CMD[cmd]
    if nm=="TEXADDR0": taddr=arg
    elif nm=="TEXBUFW0":
        tbw=arg&0xffff; hi=(arg>>16)&0xff
        full=(taddr or 0)|(hi<<24)
        key=(full,tbw)
        if key not in seen and full:
            seen.add(key)
            print("  TEX0 addr=%#010x bufw=%d"%(full,tbw))
    elif nm=="CLUTADDR": caddr=(caddr or 0)&~0xffffff|arg
    elif nm=="CLUTADDRUP": caddr=(arg<<8)|((caddr or 0)&0xffffff)  # 근사
    elif nm=="CLUTFMT": cfmt=arg
    elif nm=="TEXFMT": tfmt=arg
print("최종 CLUTFMT=%s TEXFMT=%s CLUTADDR~=%s"%(cfmt,tfmt,hex(caddr) if caddr else None))
# 고유 TEX0 주소들
print("\n고유 TEX0 주소 전체:")
for full,bw in sorted(seen): print("  %#010x bufw=%d"%(full,bw))
