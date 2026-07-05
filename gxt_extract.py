#!/usr/bin/env python3
"""PSP ROM.WAD에서 DS_GXT 컨테이너를 전부 스캔·디코드.
EU(영어)와 JP를 각각 추출해 규모·정렬을 파악한다."""
import struct, sys, json

MAGIC = b'DS_GXT'

def scan_gxt(path):
    """WAD 전체에서 DS_GXT 시그니처를 찾아 각 컨테이너를 파싱.
    반환: list of dict{off, nstr, strings:[tuple[int]], end}"""
    data = open(path, 'rb').read()
    out = []
    pos = 0
    while True:
        i = data.find(MAGIC, pos)
        if i < 0:
            break
        pos = i + 1
        try:
            nstr = struct.unpack_from('<H', data, i+6)[0]
            if nstr == 0 or nstr > 4000:
                continue
            p = i + 8
            strings = []
            ok = True
            for _ in range(nstr):
                if p + 2 > len(data):
                    ok = False; break
                L = struct.unpack_from('<H', data, p)[0]; p += 2
                if L > 2000 or p + L*2 > len(data):
                    ok = False; break
                strings.append(struct.unpack_from(f'<{L}H', data, p)); p += L*2
            if not ok or len(strings) != nstr:
                continue
            out.append({'off': i, 'nstr': nstr, 'strings': strings, 'end': p})
        except Exception:
            continue
    return out

# --- EU 영어 디코더: ASCII 직접 + 알려진 제어코드 ---
def eu_decode(sym):
    s = []
    for c in sym:
        if 0x20 <= c < 0x7f:
            s.append(chr(c))
        elif c == 0:
            s.append('')
        elif c == 0x100:
            s.append(' ')
        else:
            s.append(f'<{c:04x}>')
    return ''.join(s)

if __name__ == '__main__':
    for name, path in [('EU', 'psp/ROM.WAD'), ('JP', 'jp/ROM.WAD')]:
        conts = scan_gxt(path)
        total = sum(c['nstr'] for c in conts)
        print(f'\n=== {name}: {len(conts)} GXT containers, {total} strings ===')
        # 문자 심볼 통계
        allsyms = {}
        for c in conts:
            for s in c['strings']:
                for sym in s:
                    allsyms[sym] = allsyms.get(sym, 0) + 1
        # ASCII 비율 (영어면 높음)
        ascii_syms = sum(v for k,v in allsyms.items() if 0x20<=k<0x7f)
        tot_syms = sum(allsyms.values())
        print(f'   total symbols={tot_syms}  ascii={ascii_syms} ({100*ascii_syms//max(1,tot_syms)}%)  distinct={len(allsyms)}')
        # 처음 몇 컨테이너 미리보기
        for c in conts[:3]:
            print(f'   @0x{c["off"]:x} nstr={c["nstr"]}')
            for s in c['strings'][:2]:
                if name=='EU':
                    print(f'      "{eu_decode(s)[:70]}"')
                else:
                    print(f'      len={len(s)} ' + ' '.join(f'{x:04x}' for x in s[:14]))
        # 저장
        with open(f'gxt_{name}.json','w',encoding='utf-8') as f:
            json.dump([{'off':c['off'],'nstr':c['nstr'],'end':c['end'],
                        'strings':[list(s) for s in c['strings']]} for c in conts], f)
        print(f'   -> gxt_{name}.json')
