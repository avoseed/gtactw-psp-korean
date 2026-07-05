# -*- coding: utf-8 -*-
"""서브에이전트 간결본(nds_short_1..5.json) 병합 + 제어코드 보존 검증 + 적합성 확인.
   - 각 새 문자열의 제어토큰(<...>)·\n 시퀀스가 정본과 동일한지 검증(다르면 거부/경고).
   - 병합 결과를 translations_nds.json에 기록.
   - fitall로 전 컨테이너 적합 확인."""
import struct, json, io, sys, re, os, glob
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
tr=json.load(open('translations.json',encoding='utf-8'))
base=json.load(open('translations_nds.json',encoding='utf-8')) if os.path.exists('translations_nds.json') else {}

TOK=re.compile(r'<([0-9a-fA-F]{2,4})>')
def tokens(s):
    """제어토큰(<...>)과 \n의 시퀀스만 추출."""
    seq=[]; i=0
    while i<len(s):
        m=TOK.match(s,i)
        if m: seq.append('<%s>'%m.group(1)); i=m.end()
        elif s[i]=='\n': seq.append('\\n'); i+=1
        elif s[i:i+2]=='\\n': seq.append('\\n'); i+=2
        else: i+=1
    return seq

merged=dict(base)
issues=[]
loaded=0
for f in sorted(glob.glob('scratchpad_review/nds_short_*.json')):
    try: d=json.load(open(f,encoding='utf-8'))
    except Exception as e: print('SKIP %s (%s)'%(f,e)); continue
    loaded+=1
    for ji,strs in d.items():
        for jsi,newk in strs.items():
            orig=tr.get(ji,{}).get(jsi,'')
            to,tn=tokens(orig),tokens(newk)
            if to!=tn:
                issues.append((ji,jsi,orig,newk,to,tn))
                continue  # 제어코드 불일치=거부(원본 정본 유지)
            merged.setdefault(ji,{})[jsi]=newk
print('로드 파일 %d개, 병합 문자열 %d컨테이너'%(loaded,len([k for k in merged if k!='98'])))
if issues:
    print('\n!! 제어코드 불일치 %d건(거부됨) — 재작업 필요:'%len(issues))
    for ji,jsi,o,n,to,tn in issues[:20]:
        print('  c%s[%s] 정본토큰=%s 새토큰=%s'%(ji,jsi,to,tn))
        print('     new=%r'%n[:60])
json.dump(merged,open('translations_nds.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('\ntranslations_nds.json 갱신 (%d컨테이너)'%len(merged))
