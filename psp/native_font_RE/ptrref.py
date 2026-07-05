# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
from capstone import *
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
OFF=0x1018; VBASE=0x8804040
def f2v(fo): return VBASE+(fo-OFF)
def v2f(va): return va-VBASE+OFF
PTR=0x08b41c38   # "PSP_Hel12x12.bin"
# 1) 포인터 배열(데이터)에서 이 값 검색
print("=== 포인터 %#x 데이터 참조 ==="%PTR)
pat=struct.pack("<I",PTR)
i=0; arr=[]
while True:
    j=d.find(pat,i)
    if j<0: break
    i=j+4; arr.append(j)
    print("  data@file%#x (va %#x). 주변 포인터배열:"%(j,f2v(j)))
    for k in range(max(0,j-16),j+24,4):
        v=struct.unpack_from("<I",d,k)[0]
        s=""
        if 0x08b30000<=v<=0x08b50000:
            fo=v2f(v); e=d.find(b'\x00',fo); s=d[fo:e][:24].decode('latin1','replace')
        print("     +%02d va%#x = %#010x  %s"%(k-j,f2v(k),v,s))
# 2) lui/addiu 즉시 로드 검색 (0x08b4 상위)
print("\n=== lui 0x08b4 + addiu 0x1c38 코드 참조 ===")
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_LITTLE_ENDIAN); md.detail=True
code=d[OFF:OFF+0x383eb4]
hi=0x08b4; lo=0x1c38
found=0
for off in range(0,len(code)-4,4):
    w=struct.unpack_from("<I",code,off)[0]
    if (w>>26)==0x0f and (w&0xffff)==hi:   # lui rt,0x08b4
        rt=(w>>16)&0x1f
        # 다음 8명령 내 addiu rt2,rt,0x1c38
        for k in range(1,9):
            w2=struct.unpack_from("<I",code,off+k*4)[0]
            if (w2>>26)==0x09 and (w2&0xffff)==lo and ((w2>>21)&0x1f)==rt:
                va=VBASE+off
                print("  글리프폰트명 로드 @va%#x"%va)
                found+=1
                s=max(0,off-8)
                for ins in md.disasm(code[s:off+k*4+8],VBASE+s):
                    print("     %#010x %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
                break
    if found>=6: break
print("코드참조:",found)
