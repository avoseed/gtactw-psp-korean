# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
allraw=open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\ge_all.bin","rb").read()
cmds_raw=allraw[:27792]; push=allraw[27792:]
TYPES={0:"INIT",1:"REGISTERS",2:"VERTICES",3:"INDICES",4:"CLUT",5:"TRANSFERSRC",
6:"MEMSET",7:"MEMCPYDEST",8:"MEMCPY",9:"DISPLAY",0x10:"TEX0",0x11:"TEX1",0x12:"TEX2",
0x13:"TEX3",0x14:"TEX4",0x15:"TEX5",0x16:"TEX6",0x17:"TEX7",0x18:"FRAMEBUF",0x19:"DISPLAYLIST"}
N=27792//9
from collections import Counter
cnt=Counter(); cmds=[]
for i in range(N):
    t=cmds_raw[i*9]; sz,ptr=struct.unpack_from("<II",cmds_raw,i*9+1)
    cmds.append((t,sz,ptr)); cnt[TYPES.get(t,'?%d'%t)]+=1
print("커맨드 %d개 타입분포:"%N,dict(cnt))
# CLUT + TEX 블록
tex=[(t,sz,ptr) for t,sz,ptr in cmds if TYPES.get(t,'').startswith("TEX")]
clut=[(t,sz,ptr) for t,sz,ptr in cmds if t==4]
print("\nTEX 블록 %d개(고유sz):"%len(tex), Counter(sz for _,sz,_ in tex))
print("CLUT 블록 %d개(고유sz):"%len(clut), Counter(sz for _,sz,_ in clut))
# 128KB(0x20000=512x512x4bpp) or 512x492 텍스처 후보
print("\n512계열 TEX(sz>=60000):")
for t,sz,ptr in tex:
    if sz>=60000: print("  %s sz=%d ptr=%#x"%(TYPES[t],sz,ptr))
# CLUT4(64B=16색*4B)
print("\nCLUT sz분포로 폰트CLUT(64B) 찾기:")
for t,sz,ptr in clut:
    if sz<=1024: 
        c=push[ptr:ptr+sz]
        print("  CLUT sz=%d ptr=%#x 첫32=%s"%(sz,ptr,c[:32].hex()))
