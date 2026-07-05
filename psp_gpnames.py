#!/usr/bin/env python3
"""GAME.PAK 전체에서 파일명 문자열 추출 → 폰트 파일 찾기 + 확장자 분포."""
import re
from collections import Counter
d = open('psp/GAME.PAK', 'rb').read()
# 파일명 패턴: ./... 또는 영숫자.확장자, 널/비ASCII로 구분
names = []
for m in re.finditer(rb'(\.?/?[\w\-/]{2,50}\.[A-Za-z0-9]{2,5})\x00', d):
    names.append((m.start(), m.group(1).decode('ascii', 'replace')))
print('파일명(널종료) 총 %d개' % len(names))
exts = Counter(n.rsplit('.', 1)[-1].lower() for _, n in names)
print('확장자 분포:', dict(exts.most_common(40)))
print('\n[폰트/텍스트/UI 관련 파일명]')
seen = set()
for o, n in names:
    nl = n.lower()
    if any(k in nl for k in ['font', 'pgf', 'fnt', 'text', 'glyph', 'char', 'gxt', 'type', 'ui', 'menu', 'hud', 'subtitle', 'sub']):
        if n not in seen:
            print('  0x%08x  %s' % (o, n))
            seen.add(n)
        if len(seen) > 60:
            break
print('\n샘플 파일명(처음 30):')
for o, n in names[:30]:
    print('  0x%08x %s' % (o, n))
