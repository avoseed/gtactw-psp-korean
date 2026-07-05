# -*- coding: utf-8 -*-
"""텍스처팩 유의미성 분석: HD 최상위 vs 원본 덤프(new\) 불투명 내용량 대조."""
import os, json
from PIL import Image
import numpy as np

TEX = r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604"
NEW = os.path.join(TEX, "new")

# 보호: 한글 폰트 아틀라스 2종 + 특수파일
PROTECT = {
 "08f0e2906bafc90f416a2dd6.png",   # 대사 한글 아틀라스
 "08e9e8d0690e1990e0e9308f.png",   # 두번째 한글 아틀라스
}
SKIP = {"08f0e290_lowres_backup.png"}

def stats(path):
    im = Image.open(path)
    w, h = im.size
    if im.mode == "P":
        im = im.convert("RGBA")
    if im.mode == "RGBA":
        a = np.asarray(im)[:, :, 3]
        opaque = a >= 8
        ratio = float(opaque.mean())
        maxa = int(a.max())
        # 불투명 영역 RGB 분산(단색 여부)
        rgb = np.asarray(im)[:, :, :3]
        if opaque.sum() > 0:
            var = float(rgb[opaque].std())
        else:
            var = 0.0
        has_alpha = True
    else:  # RGB/L 등 알파 없음 = 완전 불투명
        rgb = np.asarray(im.convert("RGB"))
        ratio = 1.0; maxa = 255
        var = float(rgb.std()); has_alpha = False
    return w, h, ratio, maxa, var, has_alpha

rows = []
top = [f for f in os.listdir(TEX) if f.lower().endswith(".png") and f not in SKIP]
for i, fn in enumerate(top):
    hp = os.path.join(TEX, fn)
    op = os.path.join(NEW, fn)
    try:
        hw, hh, hr, hmax, hvar, halpha = stats(hp)
    except Exception as e:
        rows.append({"fn": fn, "err": str(e)}); continue
    orig = None
    if os.path.exists(op):
        try:
            ow, oh, orr, omax, ovar, oalpha = stats(op)
            orig = dict(w=ow, h=oh, ratio=orr, maxa=omax, var=ovar, alpha=oalpha)
        except Exception:
            orig = None
    size = os.path.getsize(hp)
    rows.append({"fn": fn, "hw": hw, "hh": hh, "hr": hr, "hmax": hmax,
                 "hvar": hvar, "halpha": halpha, "size": size, "orig": orig})

# 분류
protect, empty, faint, redo, solid, keep = [], [], [], [], [], []
for r in rows:
    if "err" in r: continue
    fn = r["fn"]
    if fn in PROTECT:
        protect.append(r); continue
    o = r["orig"]
    # 원본 기준 불투명 내용량
    o_ratio = o["ratio"] if o else r["hr"]
    o_max = o["maxa"] if o else r["hmax"]
    # 1) 원본이 거의 투명/거의 보이지 않음 -> 무의미 제거
    if o_ratio < 0.01 or o_max < 24:
        empty.append(r); continue
    # 2) 원본엔 내용 있는데 HD가 투명해짐 -> 잘못된 업스케일(재작업)
    if r["hr"] < o_ratio * 0.3 and r["hr"] < 0.01:
        redo.append(r); continue
    # 3) 불투명하지만 사실상 단색(디테일 없음) -> 개선효과 미미
    if r["hvar"] < 3.0:
        solid.append(r); continue
    keep.append(r)

def mb(lst): return sum(x["size"] for x in lst)/1048576

print("=== 분류 결과 (총 %d) ===" % (len(rows)))
print("보호(한글폰트)     : %4d개  %7.1fMB" % (len(protect), mb(protect)))
print("유지(유의미)       : %4d개  %7.1fMB" % (len(keep), mb(keep)))
print("제거:원본도투명    : %4d개  %7.1fMB" % (len(empty), mb(empty)))
print("제거:사실상단색    : %4d개  %7.1fMB" % (len(solid), mb(solid)))
print("재작업:HD깨짐      : %4d개  %7.1fMB" % (len(redo), mb(redo)))
print()
print("제거가능 합계      : %4d개  %7.1fMB (전체 897MB중)" % (
    len(empty)+len(solid), mb(empty)+mb(solid)))
print()
# 최악 케이스: 큰 용량인데 원본 거의 투명
print("=== '큰데 거의 투명' worst 15 (제거 후보) ===")
for r in sorted(empty, key=lambda x:-x["size"])[:15]:
    o = r["orig"]
    print("  %7.2fMB  %dx%d  원본투명율=%.3f%% maxA=%d  %s" % (
        r["size"]/1048576, r["hw"], r["hh"],
        (o["ratio"]*100 if o else -1), (o["maxa"] if o else -1), r["fn"]))
print()
print("=== 재작업 후보(원본 내용有 but HD 투명) ===")
for r in redo[:20]:
    o=r["orig"]
    print("  %s  원본율=%.2f%% HD율=%.2f%%" % (r["fn"], o["ratio"]*100, r["hr"]*100))
if not redo: print("  (없음)")

json.dump({"empty":[r["fn"] for r in empty],"solid":[r["fn"] for r in solid],
           "redo":[r["fn"] for r in redo],"keep":[r["fn"] for r in keep],
           "protect":[r["fn"] for r in protect]},
          open(os.path.join(os.path.dirname(__file__),"tex_classes.json"),"w"))
print("\n-> tex_classes.json 저장")