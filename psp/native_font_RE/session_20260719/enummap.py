# -*- coding: utf-8 -*-
# PPSSPP WS: 폰트 char->record 테이블 전수 열람 (한 연결에서 전부)
import sys,io,time,base64,struct,json
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"E:\claude session\psp\native_font_RE")
from wslib import WS
ws=WS(port=13709); print("connected")
def get(ev,secs=8):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and m.get("event") in (ev,"error"): return m
    return None
def rd(a,n):
    a&=0x3fffffff  # uncached mirror 제거 (0x40011000 -> 0x00011000 스크래치패드)
    out=b""
    while len(out)<n:
        k=min(0x8000,n-len(out))
        ws.send({"event":"memory.read","address":a+len(out),"size":k}); m=get("memory.read")
        if not m or "base64" not in m: break
        out+=base64.b64decode(m["base64"])
    return out
ws.send({"event":"version"}); print("ver:",get("version") is not None)
FONT=0x8c114a0
for attempt in range(20):
    obj=rd(FONT,0xc0)
    if len(obj)<0xb0: time.sleep(3); continue
    hasharr,rectbl=struct.unpack_from("<II",obj,0xa8)
    ha=hasharr&0x3fffffff
    if (0x08000000<=ha<0x0a000000 or 0x00010000<=ha<0x00014000) and 0x08000000<=(rectbl&0x3fffffff)<0x0a000000:
        break
    time.sleep(3)
print("hasharr=%#x rectbl=%#x"%(hasharr,rectbl))
# 해시배열 0x800 u16 전부
hb=rd(hasharr,0x800*2)
heads=struct.unpack("<%dH"%0x800,hb)
used=[h for h in heads if h!=0xffff]
print("버킷 사용: %d/2048, 최대 slot=%d"%(len(used),max(used) if used else -1))
# 레코드 테이블 벌크 읽기 (8192 슬롯 = 128KB) 후 로컬에서 체인 순회
NSLOT=8192
tbl=rd(rectbl,NSLOT*0x10)
print("테이블 읽음 %d B"%len(tbl))
def recat(slot):
    o=slot*0x10
    ptr,f4=struct.unpack_from("<II",tbl,o)
    ch=struct.unpack_from("<I",tbl,o+8)[0]
    fc=struct.unpack_from("<H",tbl,o+0xc)[0]
    nxt=struct.unpack_from("<H",tbl,o+0xe)[0]
    return ptr,f4,ch,fc,nxt
seen={}
for b,h in enumerate(heads):
    slot=h; hop=0
    while slot!=0xffff and hop<200:
        if slot in seen or (slot+1)*0x10>len(tbl): break
        ptr,f4,ch,fc,nxt=recat(slot)
        seen[slot]=(ptr,f4,ch,fc)
        slot=nxt; hop+=1
print("레코드 총 %d"%len(seen))
import collections
ptrs=collections.Counter(p for p,_,_,_ in seen.values())
print("고유 블록 ptr 수:",len(ptrs))
print("블록당 글자수 분포:",collections.Counter(ptrs.values()).most_common(10))
# char 값 분석
chars=sorted(c for _,_,c,_ in seen.values())
lo=[c for c in chars if c<0x10000]
print("char<0x10000: %d개, 범위 %#x..%#x"%(len(lo),min(lo) if lo else 0,max(lo) if lo else 0))
hi=[c for c in chars if c>=0x10000]
print("char>=0x10000: %d개 예:"%len(hi),[hex(c) for c in hi[:6]])
# 한글 별칭영역 0x4162..0x4162+1470 커버?
alias=[c for c in lo if 0x4162<=c<0x4162+1470]
print("0x4162~+1470 커버: %d개"%len(alias))
# f4 의미: 같은 ptr 공유 레코드들의 f4
byptr=collections.defaultdict(list)
for slot,(p,f4,c,fc) in seen.items(): byptr[p].append((c,f4,fc))
sample=list(byptr.items())[:4]
for p,lst in sample:
    print("블록 %#x: %d글자"%(p,len(lst)), [(hex(c),hex(f4),hex(fc)) for c,f4,fc in sorted(lst)[:8]])
# 몇 개 블록 헤더 확인
for p in list(ptrs)[:5]:
    hdr=rd(p,12)
    if len(hdr)==12:
        mg,comp,dec=struct.unpack("<III",hdr)
        print("블록 %#x: magic=%#x comp=%d dec=%d"%(p,mg,comp,dec))
json.dump({hex(s):[hex(v) for v in vals] for s,vals in seen.items()},open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\63c83177-8043-4b57-a449-adf9605705ff\scratchpad\charmap.json","w"))
print("saved charmap.json")
