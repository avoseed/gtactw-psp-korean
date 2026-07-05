# -*- coding: utf-8 -*-
"""원본 vs 패치본 변경 영역(run) 측정."""
import os
BASE=r"E:\claude session"
orig=os.path.join(BASE,"원본_Grand Theft Auto - Chinatown Wars (Japan).iso")
patched=os.path.join(BASE,"Grand Theft Auto - Chinatown Wars (Japan).iso")
BLK=1<<20
fo=open(orig,"rb"); fp=open(patched,"rb")
runs=[]  # (start, length)
pos=0; run_start=None
total_changed=0
GAP=64   # 이만큼 이하로 떨어진 변경은 한 run으로 병합
last_diff=-10**9
while True:
    a=fo.read(BLK); b=fp.read(BLK)
    if not a and not b: break
    n=max(len(a),len(b))
    for i in range(n):
        ca=a[i] if i<len(a) else -1
        cb=b[i] if i<len(b) else -2
        if ca!=cb:
            total_changed+=1
            off=pos+i
            if run_start is None:
                run_start=off
            elif off-last_diff>GAP:
                runs.append((run_start,last_diff+1-run_start)); run_start=off
            last_diff=off
    pos+=n
if run_start is not None:
    runs.append((run_start,last_diff+1-run_start))
print("file size:", os.path.getsize(orig))
print("changed bytes (raw):", total_changed)
print("merged runs (gap<=%d):"%GAP, len(runs))
covered=sum(l for s,l in runs)
print("bytes covered by runs:", covered, "(%.2f MB)"%(covered/1048576))
print("run offset range: %#x .. %#x"%(runs[0][0], runs[-1][0]+runs[-1][1]) if runs else "none")
# 상위 5개 run
for s,l in sorted(runs,key=lambda r:-r[1])[:5]:
    print("  big run @%#x len=%d"%(s,l))
