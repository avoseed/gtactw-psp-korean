# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
from capstone import *
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
OFF=0x1018; VBASE=0x8804040
def v2f(va): return va-VBASE+OFF
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_LITTLE_ENDIAN); md.detail=True
def disasm(va,n=60,stop_jr=True):
    fo=v2f(va); code=d[fo:fo+n*4]
    out=[]
    for ins in md.disasm(code,va):
        out.append(ins)
        if stop_jr and ins.mnemonic=="jr" and ins.op_str=="$ra":
            # delay slot 하나 더
            pass
    return out
print("=== 폰트 로더 0x8a877f8 ===")
jal_targets=set()
for ins in disasm(0x8a877f8,80):
    t=""
    if ins.mnemonic=="jal":
        tgt=ins.op_str; jal_targets.add(tgt)
    print("  %#010x %-9s %s"%(ins.address,ins.mnemonic,ins.op_str))
    if ins.mnemonic=="jr" and ins.op_str=="$ra": 
        # print one more (delay) then stop
        pass
