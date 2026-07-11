# -*- coding: utf-8 -*-
"""근본 crashfix: (A) UI요소 할당자(0x1ff9590) 널반환→정적더미 대체[chokepoint]
   + (B) 6개 트리워커 방어 널체크. 널 UI요소 원천차단."""
import struct,sys
def r2rom(r): return r-0x02000000+0x4000
def bl(src,dst):
    off=dst-(src+4); return struct.pack('<HH',0xF000|((off>>12)&0x7FF),0xF800|((off>>1)&0x7FF))
def apply(path):
    raw=bytearray(open(path,'rb').read())
    cave=0x0216ffe8
    # --- (B) 6 tree-walkers ---
    FUNCS=[(0x0200cfbc,[0x7c03,0x2203,0x4013,0x008a,0x431a,0x7402]),(0x0200cfd8,[0x7441]),(0x0200cfe8,[0x7381]),(0x0200cff8,[0x74c1]),(0x0200d008,[0x8381,0x83c2]),(0x0200d01c,[0x7c83,0x2203,0x4393,0x1c1a,0x430a,0x7482])]
    for entry,body in FUNCS:
        eo=r2rom(entry)
        if not(raw[eo]==0x08 and raw[eo+1]==0xb5): print('  skip B 0x%x'%entry); continue
        nb=len(body); i_bl=3+nb+3; i_pop=i_bl+2; i_bxlr=i_pop+1
        def beq(fr,to): return 0xD000|(to-(fr+2))
        hws=[0x2800,beq(1,i_bxlr),0xb508]+list(body)+[0x6880,0x2800,beq(3+nb+2,i_pop)]
        data=b''.join(struct.pack('<H',h) for h in hws)+bl(cave+i_bl*2,entry)+struct.pack('<HH',0xbd08,0x4770)
        raw[r2rom(cave):r2rom(cave)+len(data)]=data
        raw[eo:eo+8]=struct.pack('<HH',0x4a00,0x4710)+struct.pack('<I',cave|1)
        cave+=len(data)+(len(data)&1)
    # align cave to 4
    if cave%4: cave+=4-(cave%4)
    # --- (A) allocator wrapper + dummy ---
    dummy=cave; cave+=0x30   # 48-byte zeroed dummy element (cave region is zeros)
    if cave%4: cave+=4-(cave%4)
    wrap=cave
    # wrapper: push{lr}; bl 0x1ff9590; cmp r0,#0; bne pop; ldr r0,[pc,#4]; pop{pc}; nop; .word dummy
    wb=bytearray()
    wb+=struct.pack('<H',0xb500)                 # push{lr}
    wb+=bl(wrap+2,0x01ff9590)                    # bl alloc
    wb+=struct.pack('<H',0x2800)                 # cmp r0,#0
    wb+=struct.pack('<H',0xd100)                 # bne +0 (to pop at wrap+0xc)
    wb+=struct.pack('<H',0x4801)                 # ldr r0,[pc,#4] -> dummy
    wb+=struct.pack('<H',0xbd00)                 # pop{pc}
    wb+=struct.pack('<H',0x0000)                 # pad
    wb+=struct.pack('<I',dummy)                  # literal = dummy addr
    raw[r2rom(wrap):r2rom(wrap)+len(wb)]=wb
    cave+=len(wb)
    # redirect call site 0x020082dc (bl 0x1ff9590) -> bl wrapper
    cs=r2rom(0x020082dc)
    assert raw[cs:cs+4]==bytes.fromhex('f1f758f9'),'call site changed: %s'%raw[cs:cs+4].hex()
    raw[cs:cs+4]=bl(0x020082dc,wrap)
    open(path,'wb').write(raw)
    print('  %s: dummy@0x%x wrapper@0x%x, callsite redirected. cave end 0x%x'%(path,dummy,wrap,cave))
apply(sys.argv[1])
