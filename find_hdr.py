from nds_gdb import GDB
import struct,sys
FUNCS=[0x02000d64,0x02000e84,0x02000fcc,0x02001164,0x020012f8,0x020014d8,0x02001624,0x02001774]
g=GDB(port=3333,timeout=8)
try: g.interrupt(timeout=4)
except Exception as e: print('intr',e,flush=True)
for f in FUNCS: print('Z1 %08x'%f, g.cmd('Z1,%x,4'%f),flush=True)
print('BPs armed. looping to catch 통계(0x420f/0x40df) render...',flush=True)
hits={}
for it in range(400):
    try: stop=g.cont(timeout=15)
    except Exception as e: print('cont timeout at iter',it,flush=True); break
    regs=g.read_regs()
    if not regs: print('no regs'); break
    pc=regs[15]; r1=regs[1]  # param_2 = string ptr
    # read first 4 codes at r1
    try: codes=struct.unpack('<4H', g.read_mem(r1,8))
    except: codes=(0,)
    # which func
    fn=min(FUNCS, key=lambda f: abs(pc-f) if pc>=f else 9999999)
    hits[fn]=hits.get(fn,0)+1
    # check if string contains 통(0x420f) or 계(0x40df)
    if any(c in (0x420f,0x40df,0x020f,0x00df) for c in codes):
        print('*** HEADER HIT iter%d: func=0x%08x pc=0x%08x r1=0x%08x codes=%s'%(it,fn,pc,r1,[hex(c) for c in codes]),flush=True)
        # dump more regs
        print('    r0-r3:',[hex(regs[i]) for i in range(4)],flush=True)
        break
    if it%40==39: print('  iter%d hits so far: %s'%(it,{hex(k):v for k,v in hits.items()}),flush=True)
print('func hit counts:',{hex(k):v for k,v in hits.items()},flush=True)
for f in FUNCS:
    try: g.cmd('z1,%x,4'%f)
    except: pass
try: g._sendpkt('c')
except: pass
print('done',flush=True)
