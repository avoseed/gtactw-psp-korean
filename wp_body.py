from nds_gdb import GDB
import struct,sys
mode=sys.argv[1] if len(sys.argv)>1 else 'read'
ADDR=0x02281dce
g=GDB(port=3333,timeout=8)
try: g.interrupt(timeout=4)
except Exception as e: print('intr',e,flush=True)
r=g.read_regs()
print('halted pc=0x%08x'%(r[15] if r else -1),flush=True)
# read the body buffer + UI struct to confirm
try:
    print('body@%08x:'%ADDR, g.read_mem(ADDR,16).hex(),flush=True)
    print('uistruct@02280f44:', g.read_mem(0x02280f44,32).hex(),flush=True)
except Exception as e: print('rd',e,flush=True)
# set watchpoint: Z2=write, Z3=read, Z4=access
z={'read':'Z3','write':'Z2','access':'Z4'}[mode]
print('%s,%08x,2 ->'%(z,ADDR), repr(g.cmd('%s,%x,2'%(z,ADDR))),flush=True)
print('ARMED %s wp, cont 40s...'%mode,flush=True)
try:
    stop=g.cont(timeout=40)
    print('STOP:',stop[:100],flush=True)
    regs=g.read_regs()
    if regs:
        print('HIT pc=0x%08x'%regs[15],flush=True)
        print('r0-r7:',' '.join('%08x'%v for v in regs[:8]),flush=True)
        print('r8-r15:',' '.join('%08x'%v for v in regs[8:16]),flush=True)
        print('code@pc-16:',g.read_mem(regs[15]-16,40).hex(),flush=True)
except Exception as e: print('wait:',e,flush=True)
try: g.cmd('z%s,%x,2'%(z[1],ADDR))
except: pass
try: g._sendpkt('c')
except: pass
print('done',flush=True)
