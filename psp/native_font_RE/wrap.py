# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
from capstone import *
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
OFF=0x1018; VBASE=0x8804040
def v2f(va): return va-VBASE+OFF
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_LITTLE_ENDIAN)
def fstart(va):
    fo=v2f(va)
    for p in range(fo,fo-0x2000,-4):
        w=struct.unpack_from("<I",d,p)[0]
        if (w>>16)==0x27bd and (w&0x8000): return VBASE+(p-OFF)
    return None
# ra=0x8b18ad4 를 포함하는 함수
fs=fstart(0x8b18ad4)
print("0x8b18ad4 포함 함수 시작=%#x"%fs)
fo=v2f(fs); code=d[fo:fo+60*4]
for ins in md.disasm(code,fs):
    mark=" <<<ra" if ins.address==0x8b18ad4 else (" (call DMA)" if ins.address==0x8b18ad0 else "")
    print("  %#010x %-9s %s%s"%(ins.address,ins.mnemonic,ins.op_str,mark))
    if ins.address>0x8b18ad4+0x20 and ins.mnemonic=="jr": break
