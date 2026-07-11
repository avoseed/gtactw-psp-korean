# -*- coding: utf-8 -*-
"""흰화면 크래시(널포인터 data abort) 방어패치.
   UI 트리워커 함수 6개(진입 널체크 없이 r0 deref)를 트램폴린+코드케이브로 널체크 추가."""
import struct, sys
ROM=sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR_crashfix.nds'
raw=bytearray(open('gtactw_jp_KR_149on.nds','rb').read())
def r2rom(ram): return ram-0x02000000+0x4000
CAVE_RAM=0x0216ffe8; CAVE_ROM=r2rom(CAVE_RAM)   # 3472B free
def bl(src,dst):
    off=dst-(src+4)
    hw1=0xF000|((off>>12)&0x7FF); hw2=0xF800|((off>>1)&0x7FF)
    return struct.pack('<HH',hw1,hw2)
# functions: (entry_ram, [body op halfwords], ) — body = instrs between push and 'ldr r0,[r0,#8]'
FUNCS=[
 (0x0200cfbc,[0x7c03,0x2203,0x4013,0x008a,0x431a,0x7402]),
 (0x0200cfd8,[0x7441]),
 (0x0200cfe8,[0x7381]),
 (0x0200cff8,[0x74c1]),
 (0x0200d008,[0x8381,0x83c2]),
 (0x0200d01c,[0x7c83,0x2203,0x4393,0x1c1a,0x430a,0x7482]),
]
cave=CAVE_RAM
report=[]
for entry,body in FUNCS:
    # verify entry is push {r3,lr}
    eo=r2rom(entry)
    assert raw[eo]==0x08 and raw[eo+1]==0xb5, 'entry not push at 0x%x'%entry
    # build cave function
    cave_start=cave
    hws=[]
    # cmp r0,#0 ; beq skip ; push {r3,lr} ; <body> ; ldr r0,[r0,#8] ; cmp r0,#0 ; beq ret ; bl entry ; ret: pop ; skip: bx lr
    # compute layout: count halfwords
    # positions (in halfwords from cave_start):
    # 0 cmp(2800) 1 beq_skip 2 push(b508) 3.. body ... ldr(6880) cmp(2800) beq_ret bl(2hw) pop(bd08) bxlr(4770)
    nbody=len(body)
    # indices:
    i_cmp1=0; i_beq_skip=1; i_push=2; i_body=3
    i_ldr=i_body+nbody; i_cmp2=i_ldr+1; i_beq_ret=i_cmp2+1; i_bl=i_beq_ret+1  # bl=2hw
    i_pop=i_bl+2; i_bxlr=i_pop+1
    # branch targets
    def beq_enc(from_idx,to_idx):
        # thumb beq: target=pc+4+imm*2, pc=addr of instr; addr=cave_start+from_idx*2; pc+4=+ (from_idx+2)*2
        imm=(to_idx-(from_idx+2))
        assert 0<=imm<128,'beq range %d'%imm
        return 0xD000|imm
    hws=[0x2800, beq_enc(i_beq_skip,i_bxlr), 0xb508]+list(body)+[0x6880,0x2800, beq_enc(i_beq_ret,i_pop)]
    # bl (recursion) to entry
    bl_addr=cave_start+i_bl*2
    blbytes=bl(bl_addr,entry)
    # assemble bytes
    data=b''.join(struct.pack('<H',h) for h in hws)+blbytes+struct.pack('<H',0xbd08)+struct.pack('<H',0x4770)
    # write cave
    co=r2rom(cave_start)
    raw[co:co+len(data)]=data
    # trampoline at entry: ldr r2,[pc,#0]; bx r2; .word cave|1
    tramp=struct.pack('<HH',0x4a00,0x4710)+struct.pack('<I',cave_start|1)
    raw[eo:eo+len(tramp)]=tramp
    report.append('func 0x%08x -> cave 0x%08x (%d B)'%(entry,cave_start,len(data)))
    cave+=len(data)
    if cave%2: cave+=1
open(ROM,'wb').write(raw)
for r in report: print(r)
print('cave used: 0x%x-0x%x (%d B). wrote %s'%(CAVE_RAM,cave,cave-CAVE_RAM,ROM))
