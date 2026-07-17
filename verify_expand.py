# -*- coding: utf-8 -*-
"""확장 ROM 반영 검증. TOC 따라 각 컨테이너 디코드 → full 번역과 비교."""
import struct, sys, io, json, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import ndspy.rom
from title_header_alias import basechar
a=json.load(open('kr_assign.json',encoding='utf-8')); rev={v:k for k,v in a.items()}
tr=json.load(open('translations.json',encoding='utf-8'))
cmap=json.load(open('nds_container_map.json',encoding='utf-8'))
slot_ov=json.load(open('nds_slot_override.json',encoding='utf-8'))

def dec(s):
    o=[]
    for c in s:
        if c==0x0a:o.append('\n')
        elif c==0x20:o.append(' ')
        elif 92<=c<=117:o.append(chr(c+5))   # JP 차트: 소문자=코드-5 역변환
        elif c==122:o.append('_')
        elif 0x21<=c<0x7f:o.append(chr(c))
        elif c in rev:o.append(basechar(rev[c]))   # 헤더 PUA 별칭은 본래 글자로 되돌려 비교
        elif 0xa8<=c<=0xc3:o.append('■')
        else:o.append('<%04x>'%c)
    return ''.join(o)
def norm(t): return re.sub(r'\s+','',re.sub(r'<[0-9a-fA-F]{2,4}>|■','',t))
def want(ji,nsi):
    if ji in slot_ov and str(nsi) in slot_ov[ji]: return slot_ov[ji][str(nsi)]
    sm=cmap[ji].get('strmap',{}); jsi=str(sm.get(str(nsi),nsi))
    return tr[ji].get(jsi,'')

# 정본으로 i→ji 매핑 (원위치 off)
base=ndspy.rom.NintendoDSRom.fromFile('gtactw_jp_KR_149on.nds')
btoc=bytes(base.files[193])
fat=struct.unpack_from('<I',btoc,0)[0]; nf=fat//8; sto=fat+8
raw=open('gtactw_jp_KR_149on.nds','rb').read()
f194s=struct.unpack_from('<I',raw,struct.unpack_from('<I',raw,0x48)[0]+194*8)[0]
off2ji={int(v['nds_off']):ji for ji,v in cmap.items()}
i2ji={}
for i in range(nf):
    eo=4+i*8; off=(struct.unpack_from('<I',btoc,eo+3)[0]&0xFFFFFF)<<8
    ji=off2ji.get(f194s+off)
    if ji: i2ji[i]=ji

# 확장 ROM TOC 디코드
ex=ndspy.rom.NintendoDSRom.fromFile('gtactw_jp_KR_149on_expand.nds')
etoc=bytes(ex.files[193]); ewad=bytes(ex.files[194])
efat=struct.unpack_from('<I',etoc,0)[0]; esto=efat+8
def cont_strings(i):
    eo=4+i*8
    off=(struct.unpack_from('<I',etoc,eo+3)[0]&0xFFFFFF)<<8
    sp=struct.unpack_from('<H',etoc,eo+6)[0]<<2
    size=struct.unpack_from('<I',etoc,esto+sp)[0]
    b=ewad[off:off+size+4096]
    if b[:6]!=b'DS_GXT': return None
    nstr=struct.unpack_from('<H',b,6)[0]; p=8; out=[]
    for _ in range(nstr):
        ln=struct.unpack_from('<H',b,p)[0]; p+=2
        out.append(dec(list(struct.unpack_from('<%dH'%ln,b,p)))); p+=2*ln
    return out

# 핵심 컨테이너 확인
CHECK={'90':'스팸이메일','96':'케니','98':'?','94':'이메일','95':'이메일','78':'미션'}
ji2i={v:k for k,v in i2ji.items()}
for ji,desc in CHECK.items():
    i=ji2i.get(ji)
    if i is None: print('c%s: 미발견'%ji); continue
    strs=cont_strings(i)
    if strs is None: print('c%s: DS_GXT아님'%ji); continue
    # nds_si 0..n, full과 비교
    n=len(strs); m=miss=0
    for si in range(n):
        w=want(ji,si)
        if not norm(w): continue
        if norm(strs[si])==norm(w): m+=1
        else: miss+=1
    print('c%s(%s): 일치 %d/%d %s'%(ji,desc,m,m+miss,'✅완전판' if miss==0 else '⚠%d불일치'%miss))

# 전체 일치율
tot=mis=0
for i,ji in i2ji.items():
    if ji=='149' or ji not in tr: continue
    strs=cont_strings(i)
    if strs is None: continue
    for si in range(len(strs)):
        w=want(ji,si)
        if not norm(w): continue
        if norm(strs[si])==norm(w): tot+=1
        else: mis+=1
print('\n전체(149제외): 일치 %d, 불일치 %d (%.1f%%)'%(tot,mis,100*tot/max(1,tot+mis)))
