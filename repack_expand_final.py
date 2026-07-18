# -*- coding: utf-8 -*-
"""용량 확장 최종 리패커: 부족 컨테이너를 full 번역으로 game.pak 끝에 재배치.
TOC(#193) 위치·크기 유지(오프셋/size 필드만 in-place), game.pak(#194) 끝 확장.
검증E로 방식 확인됨. 사용: py repack_expand_final.py [--apply]"""
import struct, sys, io, json, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import ndspy.rom
from title_header_alias import apply_alias
SRC='gtactw_jp_KR_149on.nds'
OUT='gtactw_jp_KR_149on_expand.nds'
APPLY='--apply' in sys.argv
WITH149='--with149' in sys.argv
if WITH149: OUT='gtactw_test_149expand.nds'

tr=json.load(open('translations.json',encoding='utf-8'))
cmap=json.load(open('nds_container_map.json',encoding='utf-8'))
assign=json.load(open('kr_assign.json',encoding='utf-8'))
slot_ov=json.load(open('nds_slot_override.json',encoding='utf-8')) if os.path.exists('nds_slot_override.json') else {}

# --- enc_string (repack_all 이식) ---
BTN_NDS={0xff10:0xa8,0xff11:0xa9,0xff12:0xaa,0xff13:0xab,0xff14:0xac,0xff15:0xad,0xff16:0xae,0xff17:0xaf,0xff18:0xb0,0xff19:0xb1,0xff1a:0xb2,0xff1b:0xb3,0xff1c:0xb4,0xff1d:0xb5,0xff1e:0xb6,0xff1f:0xb7,0xff20:0xb8,0xff21:0xb9,0xff22:0xb9,0xff23:0xba,0xff27:0xbe,0xff28:0xbf,0xff2d:0xac,0xff2e:0xad,0xff2f:0xac,0xff30:0xad,0xff31:0xbd,0xff0f:0xff0c}
BTN_DROP={0xff32,0xff33}
TOK=__import__('re').compile(r'<([0-9a-fA-F]{2,4})>')
def tokenize(v):
    out=[];i=0
    while i<len(v):
        m=TOK.match(v,i)
        if m: out.append(('ctrl',int(m.group(1),16)));i=m.end()
        else: out.append(('ch',v[i]));i+=1
    return out
def enc_string(text,orig_icons=None):
    out=[];bi=0
    for typ,val in tokenize(text):
        if typ=='ctrl':
            if val in BTN_DROP: continue
            if val in BTN_NDS:
                out.append(orig_icons[bi] if (orig_icons is not None and bi<len(orig_icons)) else BTN_NDS[val]);bi+=1
            else: out.append(val)
        else:
            o=ord(val)
            if val=='\n': out.append(0x0a)
            elif val==' ': out.append(0x20)
            # JP 차트 정합(2026-07-12): 소문자=코드-5(92~117, small-caps 렌더와 동일 슬롯),
            # '_'=122(원본 미사용 슬롯에 페인트). ascii_dalmoori.py와 세트.
            elif 97<=o<=122: out.append(o-5)
            elif o==95: out.append(122)
            elif 0x21<=o<0x7f: out.append(o)
            elif val in assign: out.append(assign[val] if assign[val]>=0x4000 else (0x4000|assign[val]))
            else: out.append(0x20)
    return out
def tstr(ji,info,si):
    # 헤더 문자열('주의'/'경고')은 PUA 별칭으로 치환 → 헤더 전용 큰 글리프 슬롯을 쓴다.
    # (nds_full_kr.tstr/tstr_full과 반드시 같은 규칙. 안 그러면 별칭이 assign에 없어 공백으로 떨어진다.)
    if ji in slot_ov and str(si) in slot_ov[ji]: return apply_alias(slot_ov[ji][str(si)])
    sm=info.get('strmap'); jsi=str(sm.get(str(si),si)) if sm else str(si)
    return apply_alias(tr[ji].get(jsi,''))

def build_full(ji,info,orig):
    """orig=현재 컨테이너 bytes(DS_GXT..). full 번역으로 재인코딩."""
    nstr=struct.unpack_from('<H',orig,6)[0]; p=8; ostr=[]
    for _ in range(nstr):
        ln=struct.unpack_from('<H',orig,p)[0]; p+=2
        ostr.append(list(struct.unpack_from('<%dH'%ln,orig,p))); p+=2*ln
    # ★2026-07-13 원복: nds69는 사망/미션결과 배너 아래 줄. JP 원문 = 「ミッション失敗」(미션 실패).
    #   과거 PSP 메뉴힌트 '<ff31><ff16> 이동'이 강제매칭돼 들어온 걸 십자키 커스텀 글리프로
    #   다듬었으나, 일판엔 없는 UI라 사용자 지시로 제거. slot_override(149.69/70)로 원문 복원.
    SPECIAL149={}
    out=[]
    for si in range(nstr):
        if si in SPECIAL149: out.append(list(SPECIAL149[si])); continue
        t=tstr(ji,info,si)
        if t.strip()=='<ffa0>' or t=='': out.append(list(ostr[si])); continue
        oic=[c for c in ostr[si] if 0xa8<=c<=0xc3]
        out.append(enc_string(t,oic))
    buf=bytearray(b'DS_GXT'); buf+=struct.pack('<H',nstr)
    for s in out:
        buf+=struct.pack('<H',len(s)); buf+=struct.pack('<%dH'%len(s),*s)
    return bytes(buf)

# --- TOC/wad 파싱 ---
rom=ndspy.rom.NintendoDSRom.fromFile(SRC)
toc=bytes(rom.files[193]); wad=bytes(rom.files[194])
fat=struct.unpack_from('<I',toc,0)[0]; nf=fat//8; sto=fat+8
raw=bytearray(open(SRC,'rb').read())
fat_off=struct.unpack_from('<I',raw,0x48)[0]
nfiles=struct.unpack_from('<I',raw,0x4c)[0]//8
f194s,f194e=struct.unpack_from('<II',raw,fat_off+194*8)
t193s=struct.unpack_from('<I',raw,fat_off+193*8)[0]

res=[]
from collections import Counter
for i in range(nf):
    eo=4+i*8
    off=(struct.unpack_from('<I',toc,eo+3)[0]&0xFFFFFF)<<8
    sp=struct.unpack_from('<H',toc,eo+6)[0]
    size=struct.unpack_from('<I',toc,sto+(sp<<2))[0]
    res.append((i,off,sp,size))
spc=Counter(r[2] for r in res)
off2ji={int(v['nds_off']):ji for ji,v in cmap.items()}

# 모든 DS_GXT 컨테이너를 full 재인코딩. 현재와 다르면 game.pak 끝 재배치(비확장 포함).
final_size={r[0]: r[3] for r in res}
newdata={}
for i,off,sp,size in res:
    if wad[off:off+6]!=b'DS_GXT': continue
    ji=off2ji.get(f194s+off)
    if ji is None or ji not in tr: continue
    if ji=='149' and not WITH149: continue
    orig=wad[off:off+size+4096]
    try:
        nd=build_full(ji,cmap[ji],orig)
    except Exception as ex:
        print('  [skip 파싱실패] c%s i=%d: %s'%(ji,i,ex)); continue
    # full 인코딩이 현재 데이터와 다르면(번역/40글자 반영) 재배치 대상.
    # ★2026-07-18: len(nd)>size 조건 추가 — 컨테이너가 in-place로 이미 확장 기록돼
    #   내용이 같아도 TOC size가 옛값이면 게임이 size만큼만 읽어 끝 슬롯들이 잘림
    #   (실기 '-'잘림/매니저 컷씬 '죽을 뻔했다고' 소실의 근본 원인, 104개 해당).
    #   GDB 라이브로 확정: 게임 read가 TOC size(0xa64)에서 끊겨 c37.44가 21코드에 컷.
    if bytes(nd)!=bytes(wad[off:off+len(nd)]) or len(nd)>size:
        newdata[i]=nd; final_size[i]=len(nd)
print('재인코딩 대상 %d개 (내용변경, 비확장포함)'%len(newdata))

# 재배치 컨테이너 size를 기존 size값으로 fit (새 슬롯 안 만들어 690 유지; 여분은 0패딩)
import bisect
existing=sorted(set(r[3] for r in res))
def fit(sz):
    k=bisect.bisect_left(existing,sz)
    return existing[k] if k<len(existing) else sz
for i in list(newdata):
    final_size[i]=fit(len(newdata[i]))
nslots=(len(toc)-sto)//4
uniq=sorted(set(final_size.values()))
print('고유 size %d개 vs 슬롯 %d개: %s'%(len(uniq),nslots,'OK' if len(uniq)<=nslots else '초과!'))
assert len(uniq)<=nslots, '고유 size 초과'
slot_of={sz:idx for idx,sz in enumerate(uniq)}

# 재인코딩 컨테이너 game.pak 끝 배치 (final_size 공간, 실데이터+0패딩)
wadend=len(wad)
placements=[]  # (i, new_off_in_wad, newdata)
cur=(wadend+0x1ff)&~0x1ff
for i in sorted(newdata):
    placements.append((i,cur,newdata[i]))
    cur=(cur+final_size[i]+0x1ff)&~0x1ff   # 슬롯크기만큼 확보(여분 0패딩)
new_wadlen=cur; add=new_wadlen-wadend
print('game.pak 0x%x→0x%x (+0x%x), 재인코딩 %d컨테이너'%(wadend,new_wadlen,add,len(placements)))

if APPLY:
    ins=bytearray(add)
    for i,no,nd in placements: ins[no-wadend:no-wadend+len(nd)]=nd
    P=f194e
    raw[P:P]=bytes(ins)
    for f in range(nfiles):
        s,e=struct.unpack_from('<II',raw,fat_off+f*8)
        if f==194: e+=add
        else:
            if s>=P: s+=add
            if e>=P: e+=add
        struct.pack_into('<II',raw,fat_off+f*8,s,e)
    struct.pack_into('<I',raw,0x80,struct.unpack_from('<I',raw,0x80)[0]+add)
    # size table 재작성 (고유값)
    for idx,sz in enumerate(uniq):
        struct.pack_into('<I',raw,t193s+sto+idx*4,sz)
    # 남은 슬롯(uniq 이후)은 0
    for idx in range(len(uniq),nslots):
        struct.pack_into('<I',raw,t193s+sto+idx*4,0)
    # 모든 리소스 TOC 엔트리 sp 갱신 + 확장분 오프셋 갱신
    new_off_map={i:no for i,no,nd in placements}
    for i in range(nf):
        eo=t193s+4+i*8
        # sp 갱신
        struct.pack_into('<H',raw,eo+6, slot_of[final_size[i]])
        # 오프셋 갱신(확장분만)
        if i in new_off_map:
            o8=new_off_map[i]>>8
            raw[eo+3]=o8&0xff; raw[eo+4]=(o8>>8)&0xff; raw[eo+5]=(o8>>16)&0xff
    CART=len(open(SRC,'rb').read())
    if len(raw)>CART and all(b in (0,0xff) for b in raw[CART:]): raw=raw[:CART]
    open(OUT,'wb').write(bytes(raw))
    print('저장 %s (%d컨테이너 확장, size table 재구성)'%(OUT,len(placements)))
else:
    print('(--apply 로 실제 반영)')
