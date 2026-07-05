#!/usr/bin/env python3
"""JP 208 컨테이너를 EU 영어 컨테이너에 정렬. nstr 시퀀스로 대응 확인."""
import json

EU = json.load(open('gxt_EU.json', encoding='utf-8'))
JP = json.load(open('gxt_JP.json', encoding='utf-8'))

def eu_decode(sym):
    s = []
    for c in sym:
        if 0x20 <= c < 0x7f: s.append(chr(c))
        elif c == 0: pass
        elif c == 0x100: s.append(' ')
        elif c == 0xff00: s.append('')      # color/control
        elif c == 0xff0c: s.append('')
        elif c == 0xff09: s.append('')
        else: s.append(f'<{c:04x}>')
    return ''.join(s)

# 1) 직접 인덱스 정렬: EU[i] vs JP[i] nstr 일치율
n = min(len(EU), len(JP))
direct = sum(1 for i in range(n) if EU[i]['nstr'] == JP[i]['nstr'])
print(f'EU={len(EU)} JP={len(JP)}  direct index nstr-match(first {n}) = {direct}/{n}')

# 2) EU에서 JP nstr 시퀀스를 슬라이딩 매칭 (EU가 앞에 여분 블록?)
jp_seq = [c['nstr'] for c in JP]
eu_seq = [c['nstr'] for c in EU]
best = (-1, 0)
for off in range(0, len(EU)-len(JP)+1):
    m = sum(1 for k in range(len(JP)) if eu_seq[off+k] == jp_seq[k])
    if m > best[1]: best = (off, m)
print(f'best sliding offset={best[0]}  match={best[1]}/{len(JP)}')

off0 = best[0]
# 3) 정렬된 상태에서 실제 텍스트 대조 (JP ascii비율 낮으니 EU 영어를 원문으로)
print('\n--- aligned samples (EU offset %d) ---' % off0)
for k in [0,1,2,50,100,150,200]:
    if k>=len(JP): break
    eu = EU[off0+k]; jp = JP[k]
    print(f'[JP {k} / EU {off0+k}] nstr {jp["nstr"]}/{eu["nstr"]}')
    for si in range(min(2, jp['nstr'], eu['nstr'])):
        print(f'    EU: "{eu_decode(eu["strings"][si])[:75]}"')

# 4) 번역 대상 규모: JP 전체 영어 텍스트 문자수
if best[1] > len(JP)*0.8:
    total_chars = 0; total_str = 0
    for k in range(len(JP)):
        eu = EU[off0+k]
        for s in eu['strings']:
            t = eu_decode(s)
            total_chars += len(t); total_str += 1
    print(f'\n번역 규모(정렬 성공): {total_str} strings, ~{total_chars} chars 영어 원문')
    # 정렬맵 저장
    json.dump({'eu_offset': off0, 'pairs': [[k, off0+k] for k in range(len(JP))]},
              open('align.json','w'))
    print('-> align.json 저장')
