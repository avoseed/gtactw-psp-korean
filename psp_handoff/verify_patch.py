# -*- coding: utf-8 -*-
"""PSP 제안 검증기. NDS gpt_handoff/verify_patch.py의 PSP판.

  py psp_handoff/verify_patch.py psp_handoff/proposals/001_162.json

검사 항목:
  1. 슬롯 유효성(컨테이너 0~207, EU 범위 내)
  2. 금지 토큰 <ff32>/<ff33>
  3. ★동적변수 보존: new의 <fefe>/<feff> 수 == PSP EN 원문 수 (매칭 오류 방지 핵심)
  4. ★NDS 어휘 차단: 터치/닌텐도/친구 코드/DS 무선/십자키 — 단 EU 원문 자체에
     해당 영문(touch/nintendo/friend code…)이 있으면 허용(PSP GXT의 NDS 잔재 문자열)
  5. ★PSP 전용 어휘 차단: translations.json은 NDS와 공유 정본 — 해당 슬롯을 표시하는
     NDS 물리슬롯에 override가 없으면 아날로그 스틱/메모리 스틱/애드혹 등 반입 금지
  6. 의도적 미번역(psp_no_translate.json) 저촉
  7. 기계 품질: 아니오(단독)/이중피동/'에 의해 ~되'/연속 공백
  8. 고정 파일 무결성(md5): gxt_EU/gxt_JP/nds_container_map/nds_keep_original
  9. 길이 증감 보고(PSP 빌더 미확정 — 정보만, +80% 초과시 경고)
"""
import json, sys, io, os, re, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

FIXED_MD5 = 'psp_handoff/fixed_md5.json'
DYN = re.compile(r'<fef[ef]>')
NDS_KO = re.compile(r'터치|닌텐도|친구 코드|DS ?무선|십자키|링크업|아래 화면|위 화면|하단 화면|마이크에')
NDS_EN = re.compile(r'touch|tap|nintendo|friend code|ds wireless|stylus|microphone|blow|link[- ]?up', re.I)
PSP_KO = re.compile(r'아날로그 스틱|메모리 스틱|애드혹|인프라스트럭처|WLAN|PSP')
BAD = [
    (re.compile(r'(?<![오요])아니오(?![가-힣])'), "'아니오'→'아니요'(질문 답변)"),
    (re.compile(r'되어지|지어지|되여지'), '이중피동'),
    (re.compile(r'에 의해 [가-힣]+되'), "번역체 수동태('에 의해 ~되')"),
    (re.compile(r'[가-힣]  +[가-힣]'), '연속 공백'),
]


def en_dec(sym):
    o = []
    for c in sym:
        if 0x20 <= c < 0x7f:
            o.append(chr(c))
        elif c == 0x100:
            o.append(' ')
    return ''.join(o)


def main():
    if len(sys.argv) < 2:
        sys.exit('사용: py psp_handoff/verify_patch.py <proposals/NNN_<컨>.json>')
    eu = json.load(open('gxt_EU.json', encoding='utf-8'))
    tr = json.load(open('translations.json', encoding='utf-8'))
    cm = json.load(open('nds_container_map.json'))
    ov = json.load(open('nds_slot_override.json', encoding='utf-8'))
    NT = {}
    if os.path.exists('psp_handoff/psp_no_translate.json'):
        for cat, v in json.load(open('psp_handoff/psp_no_translate.json', encoding='utf-8')).items():
            for loc in v:
                NT[loc] = cat

    # 8. 고정 파일 md5
    fixed = json.load(open(FIXED_MD5)) if os.path.exists(FIXED_MD5) else {}
    for fn, want in fixed.items():
        got = hashlib.md5(open(fn, 'rb').read()).hexdigest()
        if got != want:
            sys.exit('FAIL: 고정 파일 변조 %s' % fn)

    P = json.load(open(sys.argv[1], encoding='utf-8'))
    errs, warns = [], []
    for ji, dd in P.items():
        ci = int(ji)
        if not (0 <= ci <= 207):
            errs.append('%s: PSP 영문 블록(0~207) 밖' % ji)
            continue
        # NDS 역매핑: 이 json_si를 표시하는 NDS 물리슬롯(override 유무 확인용)
        sm = cm.get(ji, {}).get('strmap') or {}
        rev = {}
        for nsi, jsi in sm.items():
            rev.setdefault(str(jsi), []).append(nsi)
        old_len = new_len = 0
        for si, rec in dd.items():
            loc = '%s.%s' % (ji, si)
            new = rec.get('new')
            if not isinstance(new, str):
                errs.append(loc + ': new 없음')
                continue
            if not rec.get('en') or not rec.get('why'):
                warns.append(loc + ': 근거(en/why) 미기재 — 반려 사유')
            if int(si) >= len(eu[ci]['strings']):
                errs.append(loc + ': EU 범위 밖')
                continue
            if '<ff32>' in new or '<ff33>' in new:
                errs.append(loc + ': 금지 토큰 <ff32>/<ff33>')
            ens = eu[ci]['strings'][int(si)]
            n_dyn_en = sum(1 for c in ens if c in (0xfefe, 0xfeff))
            n_dyn_new = len(DYN.findall(new))
            if n_dyn_en != n_dyn_new:
                errs.append(loc + ': 동적변수 수 불일치 EN%d≠new%d' % (n_dyn_en, n_dyn_new))
            en_txt = en_dec(ens)
            if NDS_KO.search(new) and not NDS_EN.search(en_txt):
                errs.append(loc + ': NDS 어휘(%s) — EU 원문에 근거 없음'
                            % NDS_KO.search(new).group(0))
            nds_unprot = [n for n in rev.get(str(si), [str(si)])
                          if not (ji in ov and n in ov[ji])]
            if PSP_KO.search(new) and nds_unprot:
                errs.append(loc + ': PSP 전용 어휘(%s)인데 NDS override 미보호(슬롯 %s)'
                            % (PSP_KO.search(new).group(0), ','.join(nds_unprot)))
            if loc in NT and re.search(r'[가-힣]', new):
                errs.append(loc + ': 의도적 미번역(%s)을 한글화' % NT[loc])
            for rx, msg in BAD:
                if rx.search(new):
                    errs.append(loc + ': ' + msg)
            old = tr.get(ji, {}).get(si, '')
            old_len += len(old)
            new_len += len(new)
            if len(new) > max(len(old), len(en_txt)) * 1.8 + 10:
                warns.append(loc + ': 길이 급증 %d→%d (PSP 빌더 잘림 정책 미확정)' % (len(old), len(new)))
        print('컨테이너 %s: 길이 %+d (%d→%d)' % (ji, new_len - old_len, old_len, new_len))

    for w in warns:
        print('⚠', w)
    if errs:
        for e in errs:
            print('✗', e)
        print('결과: FAIL (%d건)' % len(errs))
        sys.exit(1)
    print('결과: PASS')


if __name__ == '__main__':
    main()
