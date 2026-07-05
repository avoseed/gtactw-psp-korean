# -*- coding: utf-8 -*-
"""경량 HD 텍스처 팩 빌드: 한글폰트 + 고유아트 42장 + textures.ini."""
import os, json, shutil
TEX = r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604"
SP = os.path.dirname(__file__)
DEST = r"E:\claude session\GTACTW-KR-최종모음\배포\GTACTW-KR-HD-lite\TEXTURES\ULJM05604"
os.makedirs(DEST, exist_ok=True)

groups = json.load(open(os.path.join(SP, "tex_groups.json")))
uniq = groups["uniq_fns"]
BROKEN = "0954b1f0b7adf680f68b45b2.png"      # HD 알파 깨짐 -> 제외(게임이 원본 사용)
FONT = "08f0e2906bafc90f416a2dd6.png"        # 한글 대사 폰트(필수)

keep = [f for f in uniq if f != BROKEN]
# 폰트가 uniq에 없으면 추가
copied = 0; total = 0
for f in [FONT] + keep:
    src = os.path.join(TEX, f)
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(DEST, f)); copied += 1
        total += os.path.getsize(src)
shutil.copy2(os.path.join(TEX, "textures.ini"), os.path.join(DEST, "textures.ini"))

print("복사 %d개 (폰트1 + 아트%d), %.1fMB" % (copied, len(keep), total/1048576))
print("제외: 깨진 업스케일", BROKEN)
print("대상:", DEST)
# 목록 저장
open(os.path.join(SP, "lean_keep_list.txt"), "w").write("\n".join([FONT]+keep))