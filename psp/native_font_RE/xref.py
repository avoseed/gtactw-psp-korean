# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
from capstone import *
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
OFF=0x1018; VBASE=0x8804040; SZ=0x383eb4
code=d[OFF:OFF+SZ]
# 모든 lui rX,0x8da 다음 addiu ...,0x4048 사이트
sites=[]
for off in range(0,len(code)-8,4):
    w=struct.unpack_from("<I",code,off)[0]
    if (w>>26)==0x0f and (w&0xffff)==0x8da:
        rt=(w>>16)&0x1f
        for k in range(1,6):
            w2=struct.unpack_from("<I",code,off+k*4)[0]
            if (w2>>26)==0x09 and (w2&0xffff)==0x4048 and ((w2>>16)&0x1f)==rt:
                sites.append(VBASE+off); break
print("디스크립터배열 참조 사이트:",len(sites))
# 함수 시작 역추적: addiu $sp,$sp,-N 가장 가까운 앞쪽
def func_start(va):
    fo=va-VBASE+OFF
    for p in range(fo,max(0,fo-0x800),-4):
        w=struct.unpack_from("<I",code,p-OFF)[0] if p>=OFF else 0
        # addiu $sp,$sp,neg  = 0x27bd????  with imm high bit set
        if (w>>16)==0x27bd and (w&0x8000):
            return VBASE+(p-OFF)
    return None
funcs={}
for s in sites:
    fs=func_start(s)
    funcs.setdefault(fs,[]).append(s)
print("\n포함 함수들:")
for fs in sorted(x for x in funcs if x):
    print("  func %#x  참조 %d곳: %s"%(fs,len(funcs[fs]),[hex(x) for x in funcs[fs]]))
# 각 함수가 texture/GU 매직주소(0x04000000 VRAM, sceGu syscalls) 참조하는지 간단판정
print("\n각 함수 VRAM(0x04000000)/큰상수 참조 여부:")
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_LITTLE_ENDIAN)
for fs in sorted(x for x in funcs if x):
    fo=fs-VBASE+OFF; blob=code[fo-OFF:fo-OFF+0x600]
    luis={}
    for ins in md.disasm(blob,fs):
        if ins.mnemonic=="lui": 
            pass
        if ins.mnemonic=="jr" and ins.op_str=="$ra": break
    # 원시 스캔 lui imm 수집
    tags=[]
    for p in range(0,0x600,4):
        w=struct.unpack_from("<I",code,fo-OFF+p)[0]
        if (w>>26)==0x0f:
            imm=w&0xffff
            if imm in (0x0400,0x0940,0x8c2,0x8c3,0x8bf,0x8b6): tags.append(hex(imm))
        if (w>>26)==0 and (w&0x3f)==0xc: tags.append("syscall")
    print("  func %#x : %s"%(fs,set(tags)))
