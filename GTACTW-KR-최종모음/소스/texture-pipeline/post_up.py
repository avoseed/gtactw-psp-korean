# -*- coding: utf-8 -*-
"""업스케일 후처리: 알파는 원본에서 클린 재생성(깨짐 원천봉쇄) + 1024 상한 + 팩 병합."""
import os
from PIL import Image
Image.MAX_IMAGE_PIXELS=None

SP  = r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad"
OUT = SP+r"\up_out"       # realesrgan 결과(RGB x4)
ORI = SP+r"\up_in"        # 원본(알파 소스)
PACK= r"E:\claude session\GTACTW-KR-최종모음\배포\GTACTW-KR-HD-lite\TEXTURES\ULJM05604"
CAP = 1024                # 모바일 안전 상한

os.makedirs(PACK, exist_ok=True)
done=0; alpha_fixed=0; capped=0; tot=0
for f in os.listdir(OUT):
    if not f.lower().endswith(".png"): continue
    up = Image.open(os.path.join(OUT,f))
    orig = Image.open(os.path.join(ORI,f))
    rgb = up.convert("RGB")
    # 알파: 원본에 알파 있으면 원본알파를 업스케일 크기로 Lanczos 재생성
    if orig.mode in ("RGBA","LA","P") and ("A" in orig.getbands() or orig.mode=="P" and "transparency" in orig.info):
        oa = orig.convert("RGBA").split()[3]
        if oa.getextrema()[0] < 255:  # 실제 투명 존재
            alpha = oa.resize(rgb.size, Image.LANCZOS)
            rgb = rgb.copy(); rgb.putalpha(alpha); alpha_fixed+=1
    # 상한
    w,h = rgb.size; m=max(w,h)
    if m > CAP:
        s=CAP/m; rgb = rgb.resize((max(1,round(w*s)),max(1,round(h*s))), Image.LANCZOS); capped+=1
    rgb.save(os.path.join(PACK,f))
    tot += os.path.getsize(os.path.join(PACK,f)); done+=1

print("병합 %d장  (알파재생성 %d, 1024상한적용 %d)" % (done, alpha_fixed, capped))
print("추가 아트 용량: %.1fMB" % (tot/1048576))
# 팩 전체 요약
allpng=[x for x in os.listdir(PACK) if x.lower().endswith(".png")]
allsz=sum(os.path.getsize(os.path.join(PACK,x)) for x in allpng)/1048576
print("최종 팩(폰트+아트) 총 %d장, %.1fMB" % (len(allpng), allsz))