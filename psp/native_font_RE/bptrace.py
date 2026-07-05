import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(); print("connected")
def get(ev,secs=5):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event") in (ev if isinstance(ev,(set,list,tuple)) else (ev,)) or m.get("event")=="error": return m
    return None
def rd(addr,size):
    ws.send({"event":"memory.read","address":addr,"size":size}); m=get("memory.read")
    return base64.b64decode(m["base64"]) if m and "base64" in m else None
ws.send({"event":"version"}); get("version")
# 함수 목록에서 폰트 클러스터 근처 이름 확인
ws.send({"event":"hle.func.list"}); m=get("hle.func.list",6)
funcs=m.get("functions",[]) if m else []
near=[f for f in funcs if 0x8a877000<=f["address"]<=0x8a89000]
print("폰트영역 함수 %d개:"%len(near))
for f in near[:25]: print("  %#010x %-20s sz=%d"%(f["address"],f["name"],f["size"]))
# 실제 텍스트 그리는 상위 함수 찾기: 0x8a87cdc(width) 호출자
# 우선 width func에 BP
ws.send({"event":"cpu.breakpoint.add","address":0x8a87cdc,"enabled":True}); print("bp add:",get(("cpu.breakpoint.add","cpu.breakpoint.update"),3))
# 재개 후 히트 대기
ws.send({"event":"cpu.resume"})
hit=get(("cpu.stepping",),6)
print("BP 히트:",str(hit)[:120])
if hit:
    ws.send({"event":"cpu.getAllRegs"}); r=get("cpu.getAllRegs",4)
    if r:
        cats=r["categories"][0]; names=cats["registerNames"]; vals=cats["uintValues"] if "uintValues" in cats else cats.get("values")
        reg={names[i]:vals[i] for i in range(len(names))}
        for k in ["a0","a1","a2","a3","ra","s0","s1","sp"]:
            print("  %s=%#x"%(k,reg.get(k,0)))
        # a0 구조체 덤프(텍스트 컨텍스트 추정)
        a0=reg.get("a0",0)
        if 0x08000000<=a0<0x0a000000:
            d=rd(a0,64); print("a0 구조체@%#x:"%a0, d.hex() if d else None)
# 정리
ws.send({"event":"cpu.breakpoint.remove","address":0x8a87cdc}); 
ws.send({"event":"cpu.resume"})
