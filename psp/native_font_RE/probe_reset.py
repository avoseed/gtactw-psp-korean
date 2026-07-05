import sys,io,time; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709); print("connected")
def probe(ev,extra=None,secs=2):
    ws.send(dict(event=ev,**(extra or {}))); t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and (m.get("event")==ev or m.get("event")=="error"): 
            print("  %-26s -> %s"%(ev,str(m)[:90])); return
    print("  %-26s -> (무응답)"%ev)
ws.send({"event":"version"}); time.sleep(0.3)
for ev in ["game.reset","cpu.reset","game.reboot","cpu.reboot","game.status","game.start","boot","emu.reset","input.press","input.buttons.send","cpu.stepping"]:
    probe(ev)
