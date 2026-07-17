# -*- coding: utf-8 -*-
"""코덱스 산출물 검증기. 통과 못 하면 apply_patch.py가 거부한다.

사용: py gpt_handoff/verify_patch.py gpt_handoff/patch.json

patch.json 형식:
{
  "162": { "5": {"new": "라디오", "jp": "ラジオ", "why": "원문=ラジオ인데 'RADIO'로 표기"} },
  "149": { "692": {"new": "메신저", "jp": "メッセンジャー", "why": "..."} }
}
  new = 새 한국어 (override에 들어갈 값). jp/why = 근거(사람 검토용, 검증엔 미사용)

검사 항목(하나라도 실패하면 REJECT):
 1. 컨테이너/슬롯 존재 + NDS 슬롯범위 내       → 없는 슬롯 = 반영 안 됨(조용한 실패)
 2. 아이콘 토큰 수 == 원문 아이콘 수            → 다르면 빌더가 orig_icons를 잘못 대입
 3. PSP 전용 기호 <ff32>/<ff33> 미사용         → 빌더가 드롭 → 문장 깨짐
 4. 플랫폼 어휘 위반 없음                       → 아날로그 스틱/메모리 스틱/WLAN 스위치 등
 5. 제어토큰 문법 + 한국어 품질(아니오/이중피동/번역체 수동태/공백)
 6. 길이 예산: 컨테이너 총 코드수 증가분 보고   → 경고(확장으로 흡수 가능하나 확인 필요)
 7. strmap(nds_container_map)·keep_original 미변경 → 이걸 바꾸면 밀림 발생
"""
import struct, json, sys, io, re, os, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

BTN = set(range(0xff10, 0xff24)) | {0xff27, 0xff28, 0xff2d, 0xff2e, 0xff2f, 0xff30, 0xff31}
DROP = {0xff32, 0xff33}
TOKV = re.compile(r'<([0-9a-fA-F]{2,4})>')
BADTOK = re.compile(r'<(?![0-9a-fA-F]{2,4}>)[^>]*>')
# NDS 산출물에 나오면 안 되는 PSP 전용 어휘 (하드웨어·매체·조작만. 소셜 클럽은 NDS에도 있음!)
PSP_ONLY = [(r'아날로그\s*스틱', 'PSP 조작'), (r'메모리\s*스틱', 'PSP 매체'),
            (r'WLAN\s*스위치', 'PSP 하드웨어'), (r'애드혹|애드훅', 'PSP 무선'),
            (r'인프라스트럭처', 'PSP 무선'), (r'\bUMD\b', 'PSP 매체'), (r'\bPSP\b', 'PSP 기기')]
# 한국어 품질 — 기계로 잡히는 것만. 나머지는 사람/모델 판단.
KO_STYLE = [
    (r'아니오', '질문 답변은 "아니요"(아니오=하오체 종결어미)'),
    (r'[가-힣]+되어지', '이중피동 — "-되어지다"는 비문. "-되다"로'),
    (r'[가-힣]+지어지', '이중피동 — "-지어지다". 능동으로'),
    (r'[가-힣]+에\s*의해\s*[가-힣]*되', '번역체 수동태 — 능동으로 바꿀 것'),
    (r'~?하는\s*것을\s*가지', '번역체 — have/take 직역'),
    (r'[가-힣]+을\s*필요가\s*있', '번역체 — "-해야 한다"로'),
    (r'[ ]{2,}', '연속 공백'),
    (r'[가-힣][ ]+([,!?]|\.(?!\.))', '문장부호 앞 공백(말줄임표 \'...\' 는 정상)'),
]


def style_body(t):
    """품질검사용 본문. 토큰은 '한 글자'로 치환한다 —
    지워버리면 토큰 주변 공백이 붙어 '연속 공백' 오탐이 나고, 줄바꿈은 검사 대상이 아니다."""
    return TOKV.sub('\x01', t).replace('\n', '\x02')


def load_no_translate():
    """의도적 미번역 슬롯 → {loc: (유형, 사유)}. 여기 있는 걸 한글로 바꾸면 거부한다."""
    p = 'gpt_handoff/no_translate.json'
    if not os.path.exists(p):
        return {}
    d = json.load(open(p, encoding='utf-8'))
    out = {}
    for cat, v in d.get('유형별', {}).items():
        for s in v['slots']:
            out[s['loc']] = (cat, v['rule'])
    for ji, sis in d.get('keep_original', {}).get('슬롯', {}).items():
        for si in sis:
            out['%s.%d' % (ji, si)] = ('keep_original', '빌더가 일본어 원문을 표시하는 슬롯')
    return out


NO_TR = load_no_translate()

raw = open('gtactw_jp.nds', 'rb').read()
cm = json.load(open('nds_container_map.json'))


def read_c(off, ns):
    s = []
    p = off + 8
    for _ in range(ns):
        ln = struct.unpack_from('<H', raw, p)[0]
        p += 2
        s.append(list(struct.unpack_from('<%dH' % ln, raw, p)))
        p += 2 * ln
    return s


def enc_len(t):
    """빌드 후 코드수 추정 = 본문글자 + 모든 토큰(제어·아이콘 각 1코드)."""
    return len(TOKV.sub('', t)) + len(TOKV.findall(t))


def main():
    if len(sys.argv) < 2:
        sys.exit('사용: py gpt_handoff/verify_patch.py <patch.json>')
    P = json.load(open(sys.argv[1], encoding='utf-8'))

    # --- 7. 구조 파일 무결성 ---
    # ★strmap(nds_container_map)과 keep_original만 진짜 동결 대상이다. 이걸 바꾸면 밀림이 난다.
    #   translations.json / translations_nds.json은 '정본'이라 품질 교정 시 편집이 정상이다
    #   (strmap을 안 건드리므로 밀림 위험 없음. PSP판에도 함께 반영됨).
    base = 'gpt_handoff/baseline'
    frozen_bad = []
    for f in ['nds_container_map.json', 'nds_keep_original.json']:
        a = hashlib.md5(open(f, 'rb').read()).hexdigest()
        b = hashlib.md5(open(os.path.join(base, f), 'rb').read()).hexdigest()
        if a != b:
            frozen_bad.append(f)

    errs, warns = [], []
    delta = {}
    n = 0
    for ji, d in P.items():
        if ji not in cm:
            errs.append('컨테이너 %s: nds_container_map에 없음' % ji)
            continue
        nstr = int(cm[ji]['nstr'])
        nds = read_c(int(cm[ji]['nds_off']), nstr)
        for si, rec in d.items():
            n += 1
            loc = '%s.%s' % (ji, si)
            if not isinstance(rec, dict) or 'new' not in rec:
                errs.append('%s: {"new": "..."} 형식이 아님' % loc)
                continue
            v = rec['new']
            if int(si) >= nstr:
                errs.append('%s: NDS 슬롯범위(%d) 밖 → 반영되지 않음' % (loc, nstr))
                continue
            orig = nds[int(si)]
            # 2. 아이콘 수
            want = sum(1 for x in orig if 0xa8 <= x <= 0xc3)
            got = sum(1 for h in TOKV.findall(v) if int(h, 16) in BTN)
            if want != got:
                errs.append('%s: 아이콘 토큰 %d개 필요(원문) vs %d개 작성' % (loc, want, got))
            # 3. PSP 전용 기호
            if any(int(h, 16) in DROP for h in TOKV.findall(v)):
                errs.append('%s: <ff32>/<ff33>은 빌드시 삭제됨 → 사용 금지' % loc)
            # 4. 플랫폼 어휘
            body = TOKV.sub('', v)
            for pat, why in PSP_ONLY:
                if re.search(pat, body, re.I):
                    errs.append('%s: PSP 전용 어휘(%s): %s' % (loc, why, pat))
            # 5. 토큰 문법
            if BADTOK.search(v):
                errs.append('%s: 토큰 문법 오류(<xxxx> 형식 아님)' % loc)
            # 5b. 한국어 품질 (새로 쓴 문장이 스스로 번역체가 되지 않도록)
            for pat, why in KO_STYLE:
                if re.search(pat, style_body(v)):
                    errs.append('%s: 한국어 품질 — %s' % (loc, why))
            # 5c. ★의도적 미번역 슬롯을 한글로 바꾸려는 시도 차단
            if loc in NO_TR:
                cat, why = NO_TR[loc]
                if re.search(r'[가-힣]', TOKV.sub('', v)):
                    errs.append('%s: [%s] 의도적 미번역 슬롯 — %s\n'
                                '         (정말 고쳐야 한다면 no_translate.json에서 먼저 제외하고 근거를 남길 것)'
                                % (loc, cat, why))
            # 6. 길이
            delta[ji] = delta.get(ji, 0) + (enc_len(v) - len(orig))

    print('=== 코덱스 패치 검증 ===')
    print('대상: %d슬롯 / %d컨테이너\n' % (n, len(P)))
    if frozen_bad:
        errs.insert(0, '★고정 파일이 변경됨(절대 금지): %s — baseline에서 복원하세요' % ', '.join(frozen_bad))
    print('컨테이너별 코드 증감(양수=용량 압박):')
    for ji, dd in sorted(delta.items(), key=lambda x: -x[1]):
        mark = '  ← 확장 필요할 수 있음' if dd > 40 else ''
        print('  %-5s %+d%s' % (ji, dd, mark))
        if dd > 40:
            warns.append('%s: 코드 %+d — 빌드 로그의 trimmed 확인 필수' % (ji, dd))
    print()
    for w in warns:
        print('[경고] %s' % w)
    for e in errs:
        print('[오류] %s' % e)
    print()
    if errs:
        print('결과: REJECT (%d 오류) — apply_patch.py가 거부합니다' % len(errs))
        sys.exit(1)
    print('결과: PASS%s' % ('  (경고 %d건은 빌드 후 확인)' % len(warns) if warns else ''))


if __name__ == '__main__':
    main()
