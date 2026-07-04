#!/usr/bin/env python3
"""NDS 인트로(컨테이너 36) 한글화 빌더 — §7-4 해결(글리프쓰기 cmapbase=fa-0x7c) 후 투입.

방법(실기 검증된 모델):
  - GXT 코드 C 의 폰트 레코드 = cmapbase + (C & 0x3fff)*4  → (w, fl, off)
  - 글리프 비트맵 = cmapbase + off, w바이트, 1bpp(bit y=row y). cmapbase = fa - 0x7c.
  - 대사폰트는 컬럼 드롭 없음(§7-6). dalmoori 8px 를 폰트 슬롯에 직접 페인트.
파이프라인:
  1) NDS 인트로 컨테이너(0x7ed200, nstr89) 파싱.
  2) translations.json['36'] 한글 본문 → 고유음절 수집.
  3) 음절→폰트 rec-index 배정(width10 우선, 이름/ASCII 슬롯 제외).
  4) 각 문자열 재인코딩(prefix `ff0c..ff00 20 a` 보존 + 한글/ASCII 코드).
  5) 컨테이너 크기 ≤ 용량 확인(초과 시 경고).
  6) dalmoori 글리프를 배정 슬롯에 페인트(cmapbase+off) + 컨테이너 바이트 기록.
  산출: gtactw_jp_KRINTRO.nds
"""
import struct, json, re, sys
import importlib.util

ROM = 'gtactw_jp.nds'
OUT = 'gtactw_jp_KRINTRO.nds'
CONT_OFF = 0x7ed200          # NDS 인트로 컨테이너(nstr89) 실측
CONT_CAP = 0x7ee800 - CONT_OFF   # 다음 DS_GXT 까지 = 5632
FA_OFF = 0x1efc00
BIAS = -0x7c                 # 글리프 비트맵 base = fa + BIAS (= cmapbase)

# dalmoori 로더
spec = importlib.util.spec_from_file_location('dal', 'dalmoori_extract.py')
dal = importlib.util.module_from_spec(spec); spec.loader.exec_module(dal)
dal.TTF = 'fonts/dalmoori/dalmoori.ttf'

def font_base(raw):
    fat = struct.unpack_from('<I', raw, 0x48)[0]
    wad = struct.unpack_from('<I', raw, fat + 194*8)[0]
    return wad + FA_OFF   # 헤더(0200fd06)

def parse_container(raw, off):
    nstr = struct.unpack_from('<H', raw, off+6)[0]
    p = off+8; strings=[]
    for _ in range(nstr):
        L = struct.unpack_from('<H', raw, p)[0]; p+=2
        strings.append(list(struct.unpack_from('<%dH'%L, raw, p))); p+=L*2
    return nstr, strings, p

def build():
    raw = bytearray(open(ROM,'rb').read())
    fa = font_base(raw); cmapbase = fa + BIAS
    n_recs = struct.unpack_from('<H', raw, fa+2)[0]
    def rec(idx):
        return struct.unpack_from('<BBH', raw, cmapbase + idx*4)

    nstr, strings, end = parse_container(raw, CONT_OFF)
    assert nstr==89, nstr
    tr = json.load(open('translations.json', encoding='utf-8'))['36']

    # 각 문자열: prefix(0..a after ff00) 보존 + 한글 본문
    def korean_message(idx):
        s = tr[str(idx)]
        # <....> 제어태그 제거, ff00 뒤 \n 이후를 본문으로
        s = re.sub(r'<[0-9a-fA-F]{2,4}>','', s)
        # 남은 = 이름 + '\n' + 본문 . 첫 \n 뒤가 본문
        if '\n' in s: s = s.split('\n',1)[1]
        return s

    # 고유 음절 수집(한글 등 비ASCII)
    syls = []
    seen=set()
    for i in range(nstr):
        for ch in korean_message(i):
            o=ord(ch)
            if ch=='\n' or (0x20<=o<0x7f): continue
            if ch not in seen: seen.add(ch); syls.append(ch)
    print('unique message syllables:', len(syls))

    def ff00_pos(s):
        return s.index(0xff00) if 0xff00 in s else -1

    # 배정 풀: width==10 인 rec-index, 이름/ASCII/제어 슬롯 제외
    _m0=ff00_pos(strings[0])
    name_idx = {c & 0x3fff for c in strings[0][:_m0+1]} if _m0>=0 else set()
    reserved = set(range(0,0x80)) | name_idx | {0xff00 & 0x3fff}
    # 컨테이너36 본문에서 쓰인 인덱스 우선(로컬화)
    used=[]
    for s in strings:
        m=ff00_pos(s)
        for c in s[m+1:]:
            if c in (0x20,0x0a): continue
            if c>=0x4000:
                idx=c&0x3fff
                if idx not in reserved: used.append(idx)
    pool=[]
    seenp=set()
    for idx in used:
        if idx in seenp: continue
        w,fl,off=rec(idx)
        if w==10: seenp.add(idx); pool.append(idx)
    # 부족분: 다른 width10 인덱스로 확장
    if len(pool)<len(syls):
        for idx in range(n_recs):
            if idx in reserved or idx in seenp: continue
            w,fl,off=rec(idx)
            if w==10: seenp.add(idx); pool.append(idx)
            if len(pool)>=len(syls): break
    print('assignment pool size:', len(pool), 'need', len(syls))
    assert len(pool)>=len(syls), 'not enough width-10 slots'

    assign = {ch: pool[k] for k,ch in enumerate(syls)}

    # 문자열 재인코딩
    new_strings=[]
    for i in range(nstr):
        s=strings[i]
        m=ff00_pos(s)
        # 마커만 보존(ff0c 색/포맷 + ff00 이름|본문 구분). 화자명 코드는 인트로 밴드에
        # 미표시라 제거 → 컨테이너 용량 확보(문자열당 3코드 절약).
        prefix=[0xff0c, 0xff00]
        # 원본의 ff00 뒤 `20 a` 보존(있으면)
        sep=[]
        j=(m+1) if m>=0 else 0
        while j<len(s) and s[j] in (0x20,0x0a):
            sep.append(s[j]); j+=1
        if not sep: sep=[0x20,0x0a]
        body=[]
        for ch in korean_message(i):
            o=ord(ch)
            if ch=='\n': body.append(0x0a)
            elif ch==' ': body.append(0x20)
            elif 0x21<=o<0x7f: body.append(o)   # ASCII 구두점/숫자/영문
            else: body.append(0x4000 | assign[ch])
        new_strings.append(prefix+sep+body)

    # 컨테이너 바이트 빌드
    buf=bytearray(b'DS_GXT'); buf+=struct.pack('<H', nstr)
    for s in new_strings:
        buf+=struct.pack('<H', len(s)); buf+=struct.pack('<%dH'%len(s), *s)
    print('rebuilt container bytes=%d  cap=%d  fits=%s'%(len(buf),CONT_CAP,len(buf)<=CONT_CAP))
    if len(buf)>CONT_CAP:
        print('!! OVER CAP by',len(buf)-CONT_CAP,'bytes - need relocation')
        return

    # 글리프 페인트(dalmoori 1bpp, rec의 실제 width)
    t0,h=dal.measure_cell()
    for ch,idx in assign.items():
        w,fl,off=rec(idx)
        cols=dal.cols_of(ch,w,t0,h)
        for x in range(w):
            raw[cmapbase+off+x]=cols[x]

    # 컨테이너 기록(잔여는 0패딩)
    raw[CONT_OFF:CONT_OFF+len(buf)]=buf
    for k in range(CONT_OFF+len(buf), CONT_OFF+CONT_CAP):
        raw[k]=0
    open(OUT,'wb').write(raw)
    print('wrote',OUT)
    print('painted %d glyphs, rewrote %d strings'%(len(assign),nstr))

if __name__=='__main__':
    build()
