#!/usr/bin/env python3
"""GAME.PAK 내 './...' 파일 경로 전수 추출 → 폰트 파일 찾기."""
import re
from collections import Counter
d = open('psp/GAME.PAK', 'rb').read()
# "./path" 패턴: ./ 다음 경로문자(영숫자 _ - / .) 2~50, 널 종료
paths = []
for m in re.finditer(rb'\./([\w\-/]+(?:\.[\w]{1,5})?)\x00', d):
    p = m.group(0)[:-1].decode('ascii', 'replace')
    paths.append((m.start(), p))
print('"./" 경로 총 %d개' % len(paths))
# 폴더(첫 디렉토리) 분포
folders = Counter(p.split('/')[1] if p.count('/')>=2 else '(root)' for _,p in paths)
print('폴더 분포(top30):', dict(folders.most_common(30)))
exts = Counter(p.rsplit('.',1)[-1].lower() if '.' in p.split('/')[-1] else '(none)' for _,p in paths)
print('확장자(top30):', dict(exts.most_common(30)))
print('\n[폰트/텍스트/UI 관련 경로]')
seen=set()
for o,p in paths:
    pl=p.lower()
    if any(k in pl for k in ['font','pgf','fnt','text','glyph','char','gxt','type','/ui','menu','hud','front','title','/text','letter']):
        if p not in seen:
            print('  0x%08x %s'%(o,p)); seen.add(p)
        if len(seen)>80: break
print('\n샘플 경로(처음 40):')
for o,p in paths[:40]:
    print('  0x%08x %s'%(o,p))
