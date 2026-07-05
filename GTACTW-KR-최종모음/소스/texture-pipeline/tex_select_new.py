# -*- coding: utf-8 -*-
"""신규 덤프에서 '업스케일 가치 있는 아트'만 정밀 선별."""
import os, time, json
from collections import defaultdict
from PIL import Image
import numpy as np

NEW = r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new"
CUTOFF = time.time() - 60*60
SP = os.path.dirname(__file__)

def feats(path):
    im = Image.open(path)
    if im.mode == "P": im = im.convert("RGBA")
    if im.mode == "RGBA":
        arr = np.asarray(im).astype(np.float32); a = arr[:,:,3]
        opaque = a >= 8; oratio = float(opaque.mean()); rgb = arr[:,:,:3]
    else:
        rgb = np.asarray(im.convert("RGB")).astype(np.float32)
        oratio = 1.0; opaque = np.ones(rgb.shape[:2], bool)
    h, w = rgb.shape[:2]; gray = rgb.mean(2)
    if h>=16 and w>=16:
        sh,sw=h//16,w//16
        lowvar=float(gray[:sh*16,:sw*16].reshape(sh,16,sw,16).mean((1,3)).std())
    else: lowvar=float(gray.std())
    return w,h,oratio,lowvar

new_files=[f for f in os.listdir(NEW) if f.lower().endswith(".png")
           and os.path.getmtime(os.path.join(NEW,f))>=CUTOFF]

keep=[]; reasons=defaultdict(int)
for f in new_files:
    try: w,h,orr,low=feats(os.path.join(NEW,f))
    except: continue
    area=w*h; mx=max(w,h)
    if area < 64*64:        reasons["초소형(<64²)"]+=1; continue
    if orr < 0.15:          reasons["희소/노이즈(불투명<15%)"]+=1; continue
    if low < 5:             reasons["단색(구조없음)"]+=1; continue
    keep.append((f,w,h,orr,low))

print("신규 덤프 검사:", len(new_files))
print("업스케일 채택:", len(keep))
for k,v in sorted(reasons.items(),key=lambda x:-x[1]): print("  제외 %-22s %d"%(k,v))
# 크기 분포
from collections import Counter
cc=Counter("%dx%d"%(w,h) for _,w,h,_,_ in keep)
print("\n채택 크기분포 top12:")
for s,n in cc.most_common(12): print("  %-10s %d"%(s,n))
tot=sum(os.path.getsize(os.path.join(NEW,f)) for f,_,_,_,_ in keep)/1048576
print("\n채택 원본 합계 %.1fMB (업스케일 후 대략 x8~12 예상)"%tot)
json.dump([f for f,_,_,_,_ in keep], open(SP+r"\select_new.json","w"))
print("-> select_new.json 저장")