# -*- coding: utf-8 -*-
"""용량 부족 정량분석: 각 컨테이너 full 필요바이트 vs 현재cap(다음컨테이너까지).
부족분과, 0x200 단위로 후속을 몇 칸 밀면 해결되는지."""
import json, struct, re, sys, io, os, bisect
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tr = json.load(open('translations.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
assign = json.load(open('kr_assign.json', encoding='utf-8'))
slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8')) if os.path.exists('nds_slot_override.json') else {}
raw = bytearray(open('gtactw_jp_KR_149on.nds', 'rb').read())

BTN_NDS = {0xff10:0xa8,0xff11:0xa9,0xff12:0xaa,0xff13:0xab,0xff14:0xac,0xff15:0xad,0xff16:0xae,0xff17:0xaf,0xff18:0xb0,0xff19:0xb1,0xff1a:0xb2,0xff1b:0xb3,0xff1c:0xb4,0xff1d:0xb5,0xff1e:0xb6,0xff1f:0xb7,0xff20:0xb8,0xff21:0xb9,0xff22:0xb9,0xff23:0xba,0xff27:0xbe,0xff28:0xbf,0xff2d:0xac,0xff2e:0xad,0xff2f:0xac,0xff30:0xad,0xff31:0xbd,0xff0f:0xff0c}
BTN_DROP = {0xff32, 0xff33}
TOK = re.compile(r'<([0-9a-fA-F]{2,4})>')
def tokenize(v):
    out=[]; i=0
    while i<len(v):
        m=TOK.match(v,i)
        if m: out.append(('ctrl',int(m.group(1),16))); i=m.end()
        else: out.append(('ch',v[i])); i+=1
    return out
def enc_string(text, orig_icons=None):
    out=[]; bi=0
    for typ,val in tokenize(text):
        if typ=='ctrl':
            if val in BTN_DROP: continue
            if val in BTN_NDS:
                out.append(orig_icons[bi] if (orig_icons is not None and bi<len(orig_icons)) else BTN_NDS[val]); bi+=1
            else: out.append(val)
        else:
            o=ord(val)
            if val=='\n': out.append(0x0a)
            elif val==' ': out.append(0x20)
            elif 0x21<=o<0x7f: out.append(o)
            elif val in assign: out.append(assign[val] if assign[val]>=0x4000 else (0x4000|assign[val]))
            else: out.append(0x20)
    return out
def tstr(ji, info, si):
    if ji in slot_ov and str(si) in slot_ov[ji]: return slot_ov[ji][str(si)]
    sm=info.get('strmap'); jsi=str(sm.get(str(si),si)) if sm else str(si)
    return tr[ji].get(jsi,'')

jp = open('gtactw_jp.nds','rb').read()
allc=[]; pos=0
while True:
    i=jp.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    if 0<struct.unpack_from('<H',jp,i+6)[0]<=4000: allc.append(i)
allc=sorted(set(allc))
off2next={allc[i]:(allc[i+1]-allc[i] if i+1<len(allc) else 0x400) for i in range(len(allc))}

rows=[]
for ji,info in cmap.items():
    if ji=='149' or ji not in tr: continue
    off=int(info['nds_off']); nstr=int(info['nstr'])
    orig=[]; p=off+8
    for _ in range(nstr):
        ln=struct.unpack_from('<H',raw,p)[0]; p+=2
        orig.append(list(struct.unpack_from('<%dH'%ln,raw,p))); p+=2*ln
    cap=off2next.get(off,0x400)
    strs=[]
    for si in range(nstr):
        t=tstr(ji,info,si)
        if t.strip()=='<ffa0>' or t=='': strs.append(list(orig[si])); continue
        oic=[c for c in orig[si] if 0xa8<=c<=0xc3]
        strs.append(enc_string(t,oic))
    need=8+sum(2+2*len(s) for s in strs)
    if need>cap:
        deficit=need-cap
        blocks=(deficit+0x1ff)//0x200  # 0x200 몇 칸 밀어야
        rows.append((ji,cap,need,deficit,blocks,nstr))
rows.sort(key=lambda r:-r[3])
print('용량초과 컨테이너 %d개 (full반영 불가)' % len(rows))
print('%-5s %7s %7s %7s %5s %5s'%('cont','cap','need','부족','x200','nstr'))
for ji,cap,need,defi,blk,nstr in rows[:30]:
    print('%-5s %7d %7d %7d %5d %5d'%(ji,cap,need,defi,blk,nstr))
tot_def=sum(r[3] for r in rows)
tot_blk=sum(r[4] for r in rows)
print('\n총 부족 %d바이트, 0x200블록 총 %d칸(=%d바이트) 필요'%(tot_def,tot_blk,tot_blk*0x200))
# 이메일 컨테이너 특정
print('\n주요 이메일/스팸 컨테이너(90,94,95,96) 상태:')
for ji in ['90','94','95','96']:
    m=[r for r in rows if r[0]==ji]
    if m: print('  c%s: 부족 %d바이트 (%d x200칸)'%(ji,m[0][3],m[0][4]))
    else: print('  c%s: 갭내 반영OK'%ji)
