# -*- coding: utf-8 -*-
"""빌드 파이프라인 + 밀림 전수 검증을 한 번에. (순서를 틀리면 타이틀폰트 작업이 날아간다)

사용: py gpt_handoff/build_and_verify.py

수행:
 1. nds_full_kr.py                              → gtactw_jp_KR.nds
 2. expand_titlefont.py ... 420                 → 타이틀 슬롯 603→1023 (★빼먹으면 549자→215자로 퇴행)
 3. title_kr_patch.py                           → 타이틀 549자 페인트
 4. 글리프 보정 5종
 5. repack_expand_final.py --apply --with149    → gtactw_test_149expand.nds
 6. fix_leadcolor.py
 7. verify_expand.py                            → ★5927/0 이어야 함
 8. c149 전 슬롯 밀림 검증                        → ★불일치 0이어야 함
 9. pak TOC 잘림 불변식                          → ★"실데이터>TOC size" 0개여야 함
    (v1.2.36까지 104개 컨테이너가 이 상태로 끝 슬롯 대사가 실기에서 잘렸음.
     게임은 TOC size만큼만 읽는다 — GDB 실측. 번역 수정으로 컨테이너가 커질 때마다
     재발 가능하므로 릴리스 전 필수 차단. [[ctw-korean-width-truncation]])
"""
import subprocess, sys, io, os, struct, json, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
from title_header_alias import basechar
PY = sys.executable


def run(cmd, quiet=True):
    r = subprocess.run([PY] + cmd, capture_output=True)
    out = r.stdout.decode('utf-8', 'replace')
    if r.returncode != 0:
        print(out[-800:])
        sys.exit('실패: %s' % ' '.join(cmd))
    return out


print('[1/8] nds_full_kr')
o = run(['nds_full_kr.py'])
for line in o.splitlines():
    if 'wrote' in line or 'trimmed' in line:
        print('   ', line.strip())
        if 'trimmed' in line:
            m = re.search(r'trimmed=(\d+)', line)
            if m and int(m.group(1)) > 0:
                print('    ※ 잘림 발생 — 8단계 검증이 통과하면 확장으로 복원된 것')
print('[2/8] expand_titlefont 420')
run(['expand_titlefont.py', 'gtactw_jp_KR.nds', '_e.nds', '420'])
os.replace('_e.nds', 'gtactw_jp_KR.nds')
print('[3/8] title_kr_patch')
o = run(['title_kr_patch.py', 'gtactw_jp_KR.nds'])
tl = [l for l in o.splitlines() if '타이틀 페인트' in l]
if tl:
    print('   ', tl[-1].strip())
    m = re.search(r'(\d+)개', tl[-1])
    if not (m and int(m.group(1)) >= 549):   # 549 한글 + 헤더 별칭 4(주/의/경/고) = 553
        print('    ★경고: 549개 미만 — expand 단계 확인!')
print('[4/8] 글리프 보정')
# ★2026-07-17 v1.2.27: fix_dblrender 복원. title_kr_patch 주석/nds_full_kr:140이 명시한
#   원래 파이프라인 단계인데 build_and_verify로 통합될 때 누락됨(회귀). 2차렌더(0x2000e84,
#   off+width 쓰레기를 스프라이트 하단 절반에 재렌더)가 살아있어 글자 아래 '점'(m/t 등)을 그림.
#   ARM9 0x4f10·0x4f30 2곳만 '빈 렌더'로(2026-07-07 검증: 나머지 7곳은 정상 1차렌더라 제외).
# ★2026-07-18 v1.2.38: fix_banner_compact 추가 — 미션 배너 한글 전환(미션 성공/실패 등).
#   배너 렌더러는 가시 col0~8뿐이라 배너 글자를 Galmuri9(8px)로 재렌더해야 안 깨짐.
for s in ['fix_ye_branches.py', 'ascii_dalmoori.py', 'fix_ae_spacing.py',
          'fix_baseline_norm.py', 'fix_overlay_col0.py', 'fix_dblrender.py',
          'fix_banner_compact.py']:
    # ★fix_subtitle_width는 v1.2.35(인라인 movs#30)서 박스가 부분확대+'----' 가비지 발생.
    #   렌더가 단일 폭한계보다 복잡(다른 제약 존재)해 불안정 → 제외. GDB 동적분석 필요.
    if os.path.exists(s):
        run([s, 'gtactw_jp_KR.nds'])
print('[5/8] repack_expand_final')
import shutil
shutil.copy('gtactw_jp_KR.nds', 'gtactw_jp_KR_149on.nds')
o = run(['repack_expand_final.py', '--apply', '--with149'])
print('   ', [l for l in o.splitlines() if '저장' in l][-1].strip())
print('[6/8] fix_leadcolor')
run(['fix_leadcolor.py', 'gtactw_test_149expand.nds'])
print('[6b] 부팅 크레딧 (한글화 by 사파리얼룩말 → LICENSED 화면)')
run(['patch_bootcredit.py', 'gtactw_test_149expand.nds'])
shutil.copy('gtactw_test_149expand.nds', 'gtactw_jp_KR_149on_expand.nds')
print('[7/8] verify_expand (149 제외)')
o = run(['verify_expand.py'])
last = [l for l in o.splitlines() if '전체' in l][-1].strip()
print('   ', last)
ok7 = '불일치 0' in last

# --- 8. c149 밀림 전수 검증 ---
print('[8/8] c149 밀림 검증')
cm = json.load(open('nds_container_map.json'))
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
ov = json.load(open('nds_slot_override.json', encoding='utf-8'))
ko = json.load(open('nds_keep_original.json', encoding='utf-8'))
asg = json.load(open('kr_assign.json', encoding='utf-8'))
INV = {v: k for k, v in asg.items()}
raw = open('gtactw_test_149expand.nds', 'rb').read()
jp = open('gtactw_jp.nds', 'rb').read()


def read_c(buf, off, ns):
    s = []
    p = off + 8
    for _ in range(ns):
        ln = struct.unpack_from('<H', buf, p)[0]
        p += 2
        s.append(list(struct.unpack_from('<%dH' % ln, buf, p)))
        p += 2 * ln
    return s


def locate(ji):
    n = int(cm[ji]['nstr'])
    base = int(cm[ji]['nds_off'])
    orig = read_c(jp, base, n)
    if read_c(raw, base, n) != orig:
        return base
    pos = 0
    c = []
    while True:
        i = raw.find(b'DS_GXT', pos)
        if i < 0:
            break
        pos = i + 1
        if i != base and struct.unpack_from('<H', raw, i + 6)[0] == n:
            c.append(i)
    for h in reversed(c):
        try:
            if read_c(raw, h, n) != orig:
                return h
        except struct.error:
            pass
    return base


def dec(codes):
    o = []
    for x in codes:
        if x >= 0xfe00 or x == 0:
            continue
        if x == 0x0a:
            o.append(' ')
        elif x in INV:
            o.append(basechar(INV[x]))   # 헤더 PUA 별칭 → 본래 글자

        elif x == 122:
            o.append('_')
        elif 92 <= x <= 117:
            o.append(chr(x + 5))
        elif 0x20 <= x < 0x7f:
            o.append(chr(x))
        elif 0xa8 <= x <= 0xc3:
            pass
        else:
            o.append('?')
    return ' '.join(''.join(o).split())


info = cm['149']
n = int(info['nstr'])
c = read_c(raw, locate('149'), n)
ok = bad = 0
bads = []
for si in range(n):
    if '149' in ov and str(si) in ov['149']:
        e = ov['149'][str(si)]
    else:
        v = ko.get('149')
        if v and (si in v if isinstance(v, list) else str(si) in v):
            continue
        sm = info.get('strmap') or {}
        m = str(sm.get(str(si), si))
        e = trn.get('149', {}).get(m) or tr.get('149', {}).get(m, '')
    if not e.strip():
        continue
    exp = ' '.join(re.sub(r'<[0-9a-fA-F]{2,4}>', '', e).split())
    got = dec(c[si])
    if exp.replace(' ', '') == got.replace(' ', ''):
        ok += 1
    else:
        bad += 1
        bads.append((si, exp[:36], got[:36]))
print('    c149: 일치 %d / 불일치 %d' % (ok, bad))
for si, e, g in bads[:5]:
    print('      %d  기대=%s / 롬=%s' % (si, e, g))

# --- 9. pak TOC 잘림 불변식 (★2026-07-18 v1.2.37: 대사 잘림 근본원인 재발 차단) ---
# 게임은 각 컨테이너를 TOC(#193) size만큼만 읽는다(GDB 실측). 번역이 길어져
# 컨테이너가 커졌는데 TOC size가 안 따라오면 끝 슬롯 대사가 통째로 소실된다
# (v1.2.36까지 104개 해당 — 매니저 컷씬 '죽을 뻔했다고'·'당신의 아파트-' 등).
# repack의 len(nd)>size 재배치가 예방하지만, 여기서 최종 산출물을 전수 재검한다.
print('[9/9] pak TOC 잘림 불변식')
fat_off = struct.unpack_from('<I', raw, 0x48)[0]
f194s, _ = struct.unpack_from('<II', raw, fat_off + 194 * 8)
t193s, t193e = struct.unpack_from('<II', raw, fat_off + 193 * 8)
toc = raw[t193s:t193e]
fat = struct.unpack_from('<I', toc, 0)[0]
nf = fat // 8
sto = fat + 8
toc_bad = []
for i in range(nf):
    eo = 4 + i * 8
    off = (struct.unpack_from('<I', toc, eo + 3)[0] & 0xFFFFFF) << 8
    sp = struct.unpack_from('<H', toc, eo + 6)[0]
    size = struct.unpack_from('<I', toc, sto + (sp << 2))[0]
    a = f194s + off
    if raw[a:a + 6] != b'DS_GXT':
        continue
    ns9 = struct.unpack_from('<H', raw, a + 6)[0]
    p = a + 8
    try:
        for _ in range(ns9):
            ln = struct.unpack_from('<H', raw, p)[0]
            p += 2 + ln * 2
    except struct.error:
        toc_bad.append((i, 'parse-fail'))
        continue
    if p - a > size:
        toc_bad.append((i, '실데이터 0x%x > TOC 0x%x (+%d코드 잘림)' % (p - a, size, (p - a - size) // 2)))
print('    TOC 잘림 컨테이너: %d개' % len(toc_bad))
for i, msg in toc_bad[:8]:
    print('      toc#%d %s' % (i, msg))

print()
if ok7 and bad == 0 and not toc_bad:
    print('★ 전체 통과 — 밀림·TOC잘림 없음. 릴리스: py release.py "요약"')
else:
    print('★ 실패 — 릴리스 금지. 되돌리기: py gpt_handoff/revert.py')
    sys.exit(1)
