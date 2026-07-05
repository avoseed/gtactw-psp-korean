# -*- coding: utf-8 -*-
import struct, json, hashlib, os
BASE=r"E:\claude session"
orig=os.path.join(BASE,"원본_Grand Theft Auto - Chinatown Wars (Japan).iso")
patched=os.path.join(BASE,"Grand Theft Auto - Chinatown Wars (Japan).iso")
WAD=0x18f80000
jp=json.load(open(os.path.join(BASE,"gxt_JP.json"),encoding="utf-8"))
off=jp[36]["off"]; sz=jp[36]["end"]-jp[36]["off"]
def read(f):
    x=open(f,"rb"); x.seek(WAD+off); return x.read(min(sz,200))
o=read(orig); p=read(patched)
print("container36 differs:", o!=p)
print("orig  c36[0] syms:", [hex(x) for x in struct.unpack_from("<8H",o,8)])
print("patch c36[0] syms:", [hex(x) for x in struct.unpack_from("<8H",p,8)])
# patched should contain codepoints >= 0x4162 (Korean-assigned); orig should be JP kanji range too but different values
def md5(f):
    m=hashlib.md5(); x=open(f,"rb")
    while True:
        d=x.read(1<<20)
        if not d: break
        m.update(d)
    return m.hexdigest()
print("md5 orig   :", md5(orig))
print("md5 patched:", md5(patched))
