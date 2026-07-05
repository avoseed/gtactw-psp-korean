# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
allraw=open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\ge_all.bin","rb").read()
cmds_raw=allraw[:27792]; push=allraw[27792:]
N=27792//9
cmds=[(cmds_raw[i*9],)+struct.unpack_from("<II",cmds_raw,i*9+1) for i in range(N)]
# REGISTERS 블록(type1) = pushbuf에 u32 GE명령 배열. TEXADDR0=0xA0,TEXBUFW0=0xA8,TEXFMT=0x13,CLUTADDR=0xB0
# 폰트텍스처 = CLUT@0x800 로드 후 TEX0@0xc30. 그 근처 REGISTERS의 TEXADDR 추적.
# 각 REGISTERS 블록을 파싱해 상태누적, TEX0(type0x10) ptr=0xc30 명령 직전 TEXADDR 기록.
tex_state={"TEXADDR0":None,"TEXBUFW0":None,"TEXFMT":None,"CLUTADDR":None,"CLUTFMT":None}
results=[]
def parse_regs(ptr,sz):
    global tex_state
    blk=push[ptr:ptr+sz]
    for off in range(0,sz-4+1,4):
        w=struct.unpack_from("<I",blk,off)[0]; cmd=w>>24; arg=w&0xffffff
        if cmd==0xA0: tex_state["TEXADDR0"]=arg
        elif cmd==0xA8: tex_state["TEXBUFW0"]=arg
        elif cmd==0x13: tex_state["TEXFMT"]=arg
        elif cmd==0xB0: tex_state["CLUTADDR"]=arg
        elif cmd==0xB1: 
            # CLUTADDRUPPER: bits 16-20 = high addr
            tex_state["CLUTADDR"]=(tex_state.get("CLUTADDR") or 0)|((arg&0xf0000)<<8)
        elif cmd==0xC4: tex_state["CLUTFMT"]=arg
for t,sz,ptr in cmds:
    if t==1: parse_regs(ptr,sz)
    elif 0x10<=t<=0x17:  # TEXn bind
        if ptr==0xc30 or ptr==0x60370:  # 폰트 후보
            ta=tex_state["TEXADDR0"]; tb=tex_state["TEXBUFW0"]
            full=None
            if ta is not None and tb is not None:
                hi=(tb>>16)&0xff; full=(ta|(hi<<24))&0x0fffffff
            results.append((ptr,full,tb,tex_state["TEXFMT"],tex_state["CLUTADDR"],tex_state["CLUTFMT"]))
seen=set()
print("폰트텍스처 바인드 상태(고유):")
for ptr,full,tb,tf,ca,cf in results:
    key=(ptr,full,ca)
    if key in seen: continue
    seen.add(key)
    bufw=(tb&0xffff) if tb else None
    print("  push_ptr=%#x TEXADDR=%s bufw=%s TEXFMT=%s CLUTADDR=%s CLUTFMT=%s"%(
        ptr, hex(full) if full else None, bufw, hex(tf) if tf is not None else None,
        hex(ca) if ca else None, hex(cf) if cf is not None else None))
