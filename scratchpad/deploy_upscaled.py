# -*- coding: utf-8 -*-
"""업스케일본을 PPSSPP 교체폴더로 배포 — 단, 한글 대사폰트 아틀라스는 보호(제외)."""
import glob, os, shutil
UP=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\realesrgan\upscaled"
DST=r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604"
# 절대 덮으면 안 되는 파일(내 한글 렌더/폰트 아틀라스)
PROTECT={
 "08f0e2906bafc90f416a2dd6.png",   # 소형 대사폰트(한글 완성본)
 "08e9e8d0690e1990e0e9308f.png",   # 대형 대사폰트
}
files=glob.glob(os.path.join(UP,"*.png"))
copied=0; skipped=[]
for f in files:
    n=os.path.basename(f)
    if n in PROTECT:
        skipped.append(n); continue
    shutil.copy2(f, os.path.join(DST,n))
    copied+=1
print("upscaled available:",len(files))
print("copied to replacement folder:",copied)
print("protected (skipped):",skipped)
# 확인: 한글 아틀라스 원본(1536²) 유지됐는지
from PIL import Image
kr=os.path.join(DST,"08f0e2906bafc90f416a2dd6.png")
if os.path.exists(kr):
    print("KR dialogue atlas intact:", Image.open(kr).size)
