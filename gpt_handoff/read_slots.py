# -*- coding: utf-8 -*-
"""직독 도구: 지정 슬롯의 JP 원문을 PNG로 렌더 + 현재 화면에 나오는 한국어를 출력.

사용:
  py gpt_handoff/read_slots.py 162 5 6 7 9        # 컨테이너162의 슬롯 5,6,7,9
  py gpt_handoff/read_slots.py 149 --all          # worklist.json의 149 전체
  py gpt_handoff/read_slots.py 149 --all --start 0 --count 25   # 25개씩 끊어서

출력:
  gpt_handoff/renders/<ji>_<start>.png  ← 이 이미지를 '눈으로 읽어' 일본어를 파악한다
  표준출력에 슬롯별 [레이어] 현재 한국어

★반드시 이미지를 보고 판단할 것. 코드값만 보고 추측 금지.
"""
import struct, json, sys, io, os, argparse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

raw = open('gtactw_jp.nds', 'rb').read()          # ★클린 JP 롬 = 원문의 유일한 근거
fat = struct.unpack_from('<I', raw, 0x48)[0]
wad = struct.unpack_from('<I', raw, fat + 194 * 8)[0]
fa = wad + 0x1efc00                                # 폰트는 WAD 안. 절대주소 아님!
cb = fa - 0x7c
nrec = struct.unpack_from('<H', raw, fa + 2)[0]    # 정상값 1789

cm = json.load(open('nds_container_map.json'))
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
ov = json.load(open('nds_slot_override.json', encoding='utf-8'))
ko = json.load(open('nds_keep_original.json', encoding='utf-8'))


def gl(c):
    """코드 → (컬럼바이트열, 폭). 글리프는 8px 단일단(w바이트=w컬럼)."""
    if c >= 0xfe00 or c == 0:
        return None, 0
    i = c & 0x3fff if c >= 0x4000 else c
    if not (0 <= i < nrec):
        return None, 0
    w, fl, off = struct.unpack_from('<BBH', raw, cb + i * 4)
    if w <= 0 or off <= 0:
        return None, 0
    return list(raw[cb + off: cb + off + w]), w


def read_c(off, ns):
    s = []
    p = off + 8
    for _ in range(ns):
        ln = struct.unpack_from('<H', raw, p)[0]
        p += 2
        s.append(list(struct.unpack_from('<%dH' % ln, raw, p)))
        p += 2 * ln
    return s


def current_kr(ji, si):
    """게임 화면에 실제로 나오는 한국어. 우선순위=override > keep_orig > tr_nds > tr[strmap]."""
    if ji in ov and str(si) in ov[ji]:
        return ov[ji][str(si)], 'override'
    v = ko.get(ji)
    if v and (si in v if isinstance(v, list) else str(si) in v):
        return '(원문유지: 일본어 그대로 표시)', 'keep_orig'
    sm = cm[ji].get('strmap') or {}
    m = str(sm.get(str(si), si))
    if ji in trn and m in trn[ji]:
        return trn[ji][m], 'tr_nds(json%s)' % m
    return tr.get(ji, {}).get(m, ''), 'tr(json%s)' % m


def render(ji, sis, out, W=470, scale=4):
    info = cm[ji]
    nds = read_c(int(info['nds_off']), int(info['nstr']))
    rows = []
    for si in sis:
        lines = [[]]
        x = 0
        for c in nds[si]:
            _, w = gl(c)
            if x + w + 1 > W:
                lines.append([])
                x = 0
            lines[-1].append(c)
            x += w + 1
        rows.append((si, lines))
    H = sum(12 * len(l) for _, l in rows) + 6
    img = Image.new('L', (W + 60, H), 0)
    px = img.load()
    d = ImageDraw.Draw(img)
    y = 2
    for si, lines in rows:
        d.text((2, y), '%d' % si, fill=130)
        for ln in lines:
            x = 52
            for c in ln:
                cols, w = gl(c)
                if not cols:
                    x += 5
                    continue
                for cx in range(w):
                    for by in range(8):
                        if cols[cx] >> by & 1:
                            px[x + cx, y + by] = 255
                x += w + 1
            y += 12
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ji')
    ap.add_argument('slots', nargs='*', type=int)
    ap.add_argument('--all', action='store_true', help='worklist.json의 해당 컨테이너 전체')
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--count', type=int, default=25)
    ap.add_argument('--scale', type=int, default=4)
    ap.add_argument('--ctx', type=int, default=0,
                    help='앞뒤 N슬롯을 함께 표시 — 맥락(화자·상황) 판정에 필수')
    a = ap.parse_args()

    if a.all:
        wl = json.load(open('gpt_handoff/worklist.json', encoding='utf-8'))
        allsi = [r['si'] for r in wl.get(a.ji, [])]
        sis = allsi[a.start: a.start + a.count]
        print('컨테이너 %s 잔여 %d개 중 %d~%d 처리' % (a.ji, len(allsi), a.start, a.start + len(sis) - 1))
    else:
        sis = a.slots
    if not sis:
        print('대상 없음')
        return

    # 맥락 슬롯 확장: 대사는 앞뒤를 같이 읽어야 화자·상황을 알 수 있다
    target = set(sis)
    nstr = int(cm[a.ji]['nstr'])
    if a.ctx:
        ext = set()
        for si in sis:
            for d in range(-a.ctx, a.ctx + 1):
                if 0 <= si + d < nstr:
                    ext.add(si + d)
        sis = sorted(ext)

    out = 'gpt_handoff/renders/%s_%d.png' % (a.ji, a.start)
    render(a.ji, sis, out, scale=a.scale)
    print('JP 원문 렌더 → %s   ★이 이미지를 눈으로 읽을 것' % out)
    if a.ctx:
        print('(→ 표시가 검증 대상. 나머지는 맥락 참고용)')
    print()
    print('%-2s %-6s %-22s %s' % ('', '슬롯', '레이어', '현재 화면에 나오는 한국어'))
    for si in sis:
        t, layer = current_kr(a.ji, si)
        mark = '→' if si in target else ' '
        print('%-2s %-6d %-22s %s' % (mark, si, layer, t.replace('\n', ' | ')[:88]))


if __name__ == '__main__':
    main()
