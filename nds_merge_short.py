# -*- coding: utf-8 -*-
"""간결본/일본어길이 재작성(nds_short_*.json, jp2_*.json) 병합 + 제어코드 검증 + 적합성.
   제어토큰(<...>)·\n 시퀀스가 정본과 동일한지 검증(다르면 거부). translations_nds.json 갱신."""
import struct, json, io, sys, re, os, glob
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
tr=json.load(open('translations.json',encoding='utf-8'))
base=json.load(open('translations_nds.json',encoding='utf-8')) if os.path.exists('translations_nds.json') else {}
PAT=sys.argv[1] if len(sys.argv)>1 else 'nds_short_*.json'

TOK=re.compile(r'<([0-9a-fA-F]{2,4})>')
def tokens(s):
    seq=[]; i=0
    while i<len(s):
        m=TOK.match(s,i)
        if m: seq.append('<%s>'%m.group(1)); i=m.end()
        elif s[i]=='\n': seq.append('\\n'); i+=1
        elif s[i:i+2]=='\\n': seq.append('\\n'); i+=2
        else: i+=1
    return seq

merged=dict(base); issues=[]; loaded=0; nmerged=0
for f in sorted(glob.glob('scratchpad_review/'+PAT)):
    try: d=json.load(open(f,encoding='utf-8'))
    except Exception as e: print('SKIP %s (%s)'%(f,e)); continue
    loaded+=1
    for ji,strs in d.items():
        # 형식 정규화: {rows:[{jsi,ko}]} -> {jsi:ko}
        if isinstance(strs,dict) and 'rows' in strs and isinstance(strs['rows'],list):
            strs={str(r['jsi']):r['ko'] for r in strs['rows'] if 'jsi' in r and 'ko' in r}
        for jsi,newk in strs.items():
            if not isinstance(newk,str): continue
            orig=tr.get(ji,{}).get(jsi,'')
            if tokens(orig)!=tokens(newk):
                issues.append((ji,jsi,orig,newk)); continue
            merged.setdefault(ji,{})[jsi]=newk; nmerged+=1
print('로드 %d파일, 병합 %d문자열'%(loaded,nmerged))
if issues:
    print('\n!! 제어코드 불일치 %d건(거부):'%len(issues))
    for ji,jsi,o,n in issues[:20]:
        print('  c%s[%s] 정본토큰=%s 새토큰=%s\n     new=%r'%(ji,jsi,tokens(o),tokens(n),n[:50]))
json.dump(merged,open('translations_nds.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('translations_nds.json 갱신 (%d컨테이너)'%len(merged))
