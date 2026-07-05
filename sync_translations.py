#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정본 translations.json → 배포 스냅샷 동기화 (단일소스 강제).
정본만 편집하고 이걸 돌려 배포본을 재생성한다. 역방향 편집 금지."""
import json, hashlib, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

CANON = os.path.join(os.path.dirname(__file__), "translations.json")
DEPLOY = os.path.join(os.path.dirname(__file__), "GTACTW-KR-최종모음", "소스", "translations.json")

def md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()

tr = json.load(open(CANON, encoding="utf-8"))
json.dump(tr, open(DEPLOY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ok = md5(CANON) == md5(DEPLOY)
print("정본  :", CANON, md5(CANON))
print("배포본:", DEPLOY, md5(DEPLOY))
print("동기화", "성공" if ok else "실패")
sys.exit(0 if ok else 1)
