# -*- coding: utf-8 -*-
import io,sys,re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
VBASE=0x8804040; OFF=0x1018
for pat in [rb"Hel\d*x?\d*", rb"[A-Za-z0-9_]{2,}\.bin", rb"[A-Za-z0-9_]*[Ff]ont[A-Za-z0-9_]*", rb"PSP_[A-Za-z0-9_]+", rb"[A-Za-z0-9_]*glyph[A-Za-z0-9_]*", rb"gtafont[a-z]*"]:
    seen=set()
    for m in re.finditer(pat,d):
        s=m.group(); 
        if len(s)<3: continue
        if s in seen: continue
        seen.add(s)
        fo=m.start(); va=VBASE+(fo-OFF) if fo>=OFF else fo
        print("%-22s @file%#x va~%#x"%(s.decode('latin1'),fo,va))
        if len(seen)>=12: break
    print("---")
