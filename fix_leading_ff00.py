# -*- coding: utf-8 -*-
"""토스트 렌더 깨짐 수정(2026-07-12 실기제보): 선행 <ff00> + 후행 색상토큰 조합 제거.

실기 증거: c140[22] '<ff00>당신의 <ff0c>아파트<ff00>로 돌아가세요.' → "당신의 -"로 깨짐.
반면 동일 구조에서 선행 <ff00>만 없는 c131[14] '케니 삼촌을 그의 <ff0c>식당<ff00>에서
만나세요.'는 정상 렌더(실기 캡처). 기본색=흰색이므로 뒤에 색상토큰이 있는 문자열의
선행 <ff00>은 시각적 의미 없음 → 제거 = 원본(JP) 토큰 구조와도 일치.

대상: 이메일 제외 전 컨테이너. translations.json + translations_nds.json.
"""
import json, io, sys, re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')

EMAIL={'90','94','95','96','97','98','99','100','101','102'}  # 다토큰 실기검증 완료 렌더러
COLOR=re.compile(r'<ff0[369cC]>')

def fix(path):
    d=json.load(open(path,encoding='utf-8'))
    n=0; samples=[]
    for ji,dd in d.items():
        if ji in EMAIL or ji=='149': continue
        for k,v in list(dd.items()):
            if v.startswith('<ff00>') and COLOR.search(v[6:]):
                dd[k]=v[6:]; n+=1
                if len(samples)<8: samples.append((ji,k,v[:50]))
    json.dump(d,open(path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('%s: %d건 선행 <ff00> 제거'%(path,n))
    for s in samples: print('   c%s[%s] %r'%s)

fix('translations.json')
fix('translations_nds.json')
