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
    return va-0x80
for label,hit in [("WRITE함수",0x8b18bac)]:
    fs=fstart(hit)
    print("===== %s 시작~%#x, HIT=%#x ====="%(label,fs,hit))
    fo=v2f(fs); code=d[fo:fo+90*4]
    for ins in md.disasm(code,fs):
        mark=" <<<HIT" if ins.address==hit else ""
        print("  %#010x %-9s %s%s"%(ins.address,ins.mnemonic,ins.op_str,mark))
        if ins.address>hit+0x40 and ins.mnemonic=="jr": break
