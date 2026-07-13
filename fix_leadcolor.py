# -*- coding: utf-8 -*-
"""화자 이름 선행색상 교정 (2026-07-13): KR 선행 색상토큰을 NDS 원본 색으로 이식.
대부분(2288/2302)은 이미 일치하나 14슬롯이 PSP색(주로 ff0c)으로 어긋남 → NDS 원본 복원.
같은 길이(2바이트 토큰 값만 교체) in-place라 안전. repack 후 실행.
사용: py fix_leadcolor.py <expand_rom> [rom2 ...]
"""
import sys, io, json, struct, os
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ndspy.rom

cmap=json.load(open('nds_container_map.json',encoding='utf-8'))
jp=open('gtactw_jp.nds','rb').read()

def nds_cont(ji):
    off=int(cmap[ji]['nds_off'])
    if jp[off:off+6]!=b'DS_GXT': return None
    nstr=struct.unpack_from('<H',jp,off+6)[0]; p=off+8; s=[]
    for _ in range(nstr):
        ln=struct.unpack_from('<H',jp,p)[0]; p+=2; s.append(list(struct.unpack_from('<%dH'%ln,jp,p))); p+=2*ln
    return s

def lead_color(s):
    for c in s:
        if 0xff01<=c<=0xff0f: return c
        if c<0xff00: return None
    return None

def lead_color_pos(codes):
    """codes 리스트에서 선행 색상토큰의 인덱스(없으면 -1)."""
    for i,c in enumerate(codes):
        if 0xff01<=c<=0xff0f: return i
        if c<0xff00: return -1
    return -1

def patch_rom(path):
    rom=ndspy.rom.NintendoDSRom.fromFile(path)
    toc=bytearray(rom.files[193]); wad=bytearray(rom.files[194])
    base=open('gtactw_jp_KR_149on.nds','rb').read()
    f194s=struct.unpack_from('<I',base,struct.unpack_from('<I',base,0x48)[0]+194*8)[0]
    brom=ndspy.rom.NintendoDSRom.fromFile('gtactw_jp_KR_149on.nds')
    btoc=bytes(brom.files[193]); bfat=struct.unpack_from('<I',btoc,0)[0]; nf=bfat//8
    off2ji={int(v['nds_off']):k for k,v in cmap.items()}
    n=0
    for i in range(nf):
        eo=4+i*8
        boff=(struct.unpack_from('<I',btoc,eo+3)[0]&0xFFFFFF)<<8
        ji=off2ji.get(f194s+boff)
        if not ji: continue
        nds=nds_cont(ji)
        if nds is None: continue
        off=(struct.unpack_from('<I',toc,eo+3)[0]&0xFFFFFF)<<8
        if bytes(wad[off:off+6])!=b'DS_GXT': continue
        nstr=struct.unpack_from('<H',wad,off+6)[0]; p=off+8
        for si in range(nstr):
            ln=struct.unpack_from('<H',wad,p)[0]; strp=p+2; p+=2+2*ln
            if si>=len(nds): continue
            nc=lead_color(nds[si])
            if nc is None: continue
            codes=list(struct.unpack_from('<%dH'%ln,wad,strp))
            ci=lead_color_pos(codes)
            if ci<0: continue
            if codes[ci]!=nc:
                struct.pack_into('<H',wad,strp+ci*2,nc)  # 색상값만 교체(길이불변)
                n+=1
    rom.files[193]=bytes(toc); rom.files[194]=bytes(wad)
    # raw in-place 저장(ndspy saveToFile 금지 규약: game.pak만 바꾸므로 파일 직접 패치)
    raw=bytearray(open(path,'rb').read())
    # game.pak(파일194) 오프셋/크기
    fat=struct.unpack_from('<I',raw,0x48)[0]
    w194_off=struct.unpack_from('<I',raw,fat+194*8)[0]
    w194_end=struct.unpack_from('<I',raw,fat+194*8+4)[0]
    assert w194_end-w194_off==len(wad),'game.pak 크기 불일치'
    raw[w194_off:w194_end]=wad
    open(path,'wb').write(bytes(raw))
    print('%s: 선행색상 %d슬롯 NDS원본 복원'%(path,n))

if __name__=='__main__':
    for p in sys.argv[1:]:
        patch_rom(p)
