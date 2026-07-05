#!/usr/bin/env python3
"""자막 GXT를 한글로 in-place 패치 — 텍스트+폰트(sceFont) 경로 end-to-end 검증."""
import sys, struct, shutil

ISO = 'Grand Theft Auto - Chinatown Wars (Europe) (PSP) (PSN).iso'
OUT = 'gtactw_psp_KRTEXT.iso'
WAD_ISO = 0x19e40000
wad = open('psp/ROM.WAD', 'rb').read()

# "My father is dead" 위치
i = wad.find('My father is dead'.encode('utf-16-le'))
print('"My father is dead" @0x%x (ISO 0x%x)' % (i, WAD_ISO + i))
# 앞쪽 u16 길이 프리픽스 추정: DS_GXT 구조라 문자열은 len(u16)+chars. 앞 코드들 표시
print('codes around (u16):')
for k in range(-4, 24):
    c = struct.unpack_from('<H', wad, i + k*2)[0]
    ch = chr(c) if 32 <= c < 127 else '·'
    print('   [%+d] @0x%x = 0x%04x %s' % (k, i + k*2, c, ch))

if sys.argv[1:2] == ['patch']:
    # "My father is dead" = 17 u16 를 한글 17자로 교체 (같은 개수)
    kr = '아버지가죽었다쿠룽에서암살당했음'  # 16
    kr = (kr + '가')[:17]                      # 17로 맞춤
    assert len(kr) == 17, len(kr)
    shutil.copyfile(ISO, OUT)
    f = open(OUT, 'r+b')
    f.seek(WAD_ISO + i)
    f.write(kr.encode('utf-16-le'))
    f.flush()
    f.seek(WAD_ISO + i); chk = f.read(34)
    f.close()
    print('patched %d hangul @ISO 0x%x: %r' % (len(kr), WAD_ISO + i, chk.decode('utf-16-le')))
    print('wrote', OUT)
