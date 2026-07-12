# -*- coding: utf-8 -*-
"""ASCII 베이스라인 1px 하강 — 원본 JP 정합 (2026-07-12).

근거: 원본 JP 폰트A는 ASCII 전부(숫자·대문자·소문자) bottom=row7로 한글(가나·한자)과
베이스라인 일치. 달무리 재페인트(ascii_dalmoori)가 bot=6으로 옮겨 혼용 줄에서 숫자/영문이
1px 떠 보이고 작아 보임(사용자 지적 '크기 일정치 않음'의 주원인).

규칙(컬럼 바이트, bit y=row y):
  bot<=6 글리프: b<<1 (전체 1px 하강 → 베이스라인 row7)
  bot==7 글리프(descender g/j/p/q/y, Q꼬리): (b<<1)|(b&0x80) — 원본 JP처럼 descender를
    베이스라인에 흡수(8행 셀에 아랫공간 없음)
  ',' 제외: 점 row6+꼬리 row7 = 새 베이스라인 기준 이미 올바른 해부

대상 슬롯: identity ASCII(구두점·숫자·대문자), JP 소문자 92~117, '_'=122.
사용: py ascii_baseline_shift.py <rom> [rom2 ...]   (in-place)
"""
import os, sys, io, struct
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KR_FONT','dalmoori')
from nds_full_kr import font_base, BIAS

IDENT="!\"$%&'()*+-./0123456789:;=?@ABCDEFGHIJKLMNOPQRSTUVWXYZ~"   # ','=44 제외
SLOTS=[ord(c) for c in IDENT]+list(range(92,118))+[122]

def shift_rom(path):
    raw=bytearray(open(path,'rb').read())
    fa=font_base(raw); cb=fa+BIAS
    def rec(i): return struct.unpack_from('<BBH',raw,cb+i*4)
    n=0; squash=0
    for code in SLOTS:
        w,fl,off=rec(code)
        if w<=0 or off<=0: continue
        cols=[raw[cb+off+x] for x in range(w)]
        if not any(cols): continue
        bot=max(y for y in range(8) if any((c>>y)&1 for c in cols))
        if bot<=6:
            new=[(c<<1)&0xff for c in cols]
        else:
            new=[((c<<1)&0xff)|(c&0x80) for c in cols]; squash+=1
        for x in range(w): raw[cb+off+x]=new[x]
        n+=1
    open(path,'wb').write(bytes(raw))
    print('%s: %d슬롯 하강(그중 descender 흡수 %d)'%(path,n,squash))

if __name__=='__main__':
    for p in sys.argv[1:]:
        shift_rom(p)
