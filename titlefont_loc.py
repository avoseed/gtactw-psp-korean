# -*- coding: utf-8 -*-
"""타이틀폰트 컨테이너(#663) 동적 위치/크기 조회.
확장(expand_titlefont.py)으로 컨테이너가 game.pak 끝으로 재배치돼도 파이프라인이 따라가도록.

컨테이너 구조(re_header.py로 렌더검증):
  [0x0..0x4) 헤더 u16=2, u16=글리프수 / [0x4..) rec A / [4+N*4..) rec B / ... / 글리프
파이프라인 관례(off-by-one): 헤더를 slot0으로 세므로 `TCB + slot*4`가 곧 rec[slot-1].
 → 파이프라인 N = 헤더N + 1.
"""
import struct
CONT = 663

def locate(raw):
    """returns (TCB, N_pipeline, SIZE, header_N). raw=bytes/bytearray of ROM."""
    fat_off = struct.unpack_from('<I', raw, 0x48)[0]
    f193s = struct.unpack_from('<I', raw, fat_off+193*8)[0]
    f193e = struct.unpack_from('<I', raw, fat_off+193*8+4)[0]
    f194s = struct.unpack_from('<I', raw, fat_off+194*8)[0]
    toc = bytes(raw[f193s:f193e])
    fat = struct.unpack_from('<I', toc, 0)[0]
    sto = fat + 8
    nslots = (len(toc)-sto)//4
    off = (struct.unpack_from('<I', toc, 4+CONT*8+3)[0] & 0xFFFFFF) << 8
    sp = struct.unpack_from('<H', toc, 4+CONT*8+6)[0]
    size = struct.unpack_from('<I', toc, sto+sp*4)[0] if sp < nslots else 0
    TCB = f194s + off
    ver, hN = struct.unpack_from('<HH', raw, TCB)
    if ver != 2:
        raise RuntimeError('title폰트 헤더 ver=%d (기대 2) @0x%x' % (ver, TCB))
    return TCB, hN + 1, size, hN
