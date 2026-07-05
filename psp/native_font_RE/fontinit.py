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
    for p in range(fo,fo-0x3000,-4):
        w=struct.unpack_from("<I",d,p)[0]
        if (w>>16)==0x27bd and (w&0x8000): return VBASE+(p-OFF)
    return None
fs=fstart(0x88d1268)
print("폰트init 함수 시작=%#x"%fs)
fo=v2f(fs); code=d[fo:fo+260*4]
jals=[]
for ins in md.disasm(code,fs):
    tag=""
    if ins.mnemonic=="jal": jals.append((ins.address,ins.op_str))
    if 0x88d1240<=ins.address<=0x88d12b0: tag=" [폰트등록부]"
    print("  %#010x %-9s %s%s"%(ins.address,ins.mnemonic,ins.op_str,tag))
    if ins.address>0x88d1268+0x300 and ins.mnemonic=="jr": break
print("\n호출된 함수들(jal):")
for a,t in jals: print("  @%#x -> %s"%(a,t))
