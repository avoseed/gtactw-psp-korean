# -*- coding: utf-8 -*-
"""본문 소형폰트(dalmoori 8px) ㅎ↔모음 간격 최소조정(2026-07-11 사용자 '해 ㅎ/ㅐ 붙음').
   ㅎ·모음 모양은 원본 그대로 두고, ㅎ(cols0-3) 바로 옆 col4에 모음 세로획이 붙어(>=4행 잉크)
   시각적으로 뭉치는 '받침 없는' 글자만, 모음(cols4+)을 1px 우측 이동해 col4에 갭을 준다.
   (받침글자는 가로시프트가 받침을 깨므로 제외. 렌더는 w-1컬럼 → 최우측<=7일 때만 안전.)
   현 배정에선 '해'만 해당. 폰트영역만 수정 → 컨테이너/크래시픽스 보존.
   사용: python hchar_fix.py <rom>"""
import struct, sys, json
ROM = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR_149on.nds'
a = json.load(open('kr_assign.json', encoding='utf-8'))
raw = bytearray(open(ROM, 'rb').read())
fat = struct.unpack_from('<I', raw, 0x48)[0]; wad = struct.unpack_from('<I', raw, fat + 194 * 8)[0]
cmap = (wad + 0x1efc00) - 0x7c; n = struct.unpack_from('<H', raw, wad + 0x1efc00 + 2)[0]
VNAME = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
VERT = set('ㅏㅐㅑㅒㅓㅔㅕㅖㅣㅢ')

def main():
    done = []
    for ch, code in a.items():
        o = ord(ch)
        if not (0xAC00 <= o <= 0xD7A3) or (o - 0xAC00) // 588 != 18: continue   # 초성 ㅎ
        jung = ((o - 0xAC00) % 588) // 28; jong = (o - 0xAC00) % 28
        if VNAME[jung] not in VERT or jong > 0: continue                        # 세로모음 & 받침없음
        idx = code & 0x3fff
        if idx >= n: continue
        w, fl, off = struct.unpack_from('<BBH', raw, cmap + idx * 4)
        if not off: continue
        cols = [raw[cmap + off + x] for x in range(w)]
        rm = max([x for x in range(w) if cols[x]] + [-1])
        if bin(cols[4]).count('1') < 4 or cols[3] == 0 or rm > 7: continue      # col4 세로획+ㅎ붙음+여유
        for x in range(w - 1, 4, -1): cols[x] = cols[x - 1]                     # cols4+ 우측 1px
        cols[4] = 0
        for x in range(w): raw[cmap + off + x] = cols[x]
        done.append(ch)
    open(ROM, 'wb').write(raw)
    print('ㅎ↔모음 간격조정: %s -> %s' % (' '.join(done) if done else '(대상없음)', ROM))

if __name__ == '__main__':
    main()
