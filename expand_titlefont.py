# -*- coding: utf-8 -*-
"""타이틀폰트 컨테이너 #663 확장: 603 → 603+EXTRA 글리프 슬롯.

구조(re_header/re_gap2/re_packing.py로 해독·렌더검증):
  [0x0   ..0x4  ) 헤더 u16=2, u16=603(글리프수)
  [0x4   ..0x970) rec A 603*4  (w, fl, off)  off = 컨테이너-상대 글리프주소(bias 없음)
  [0x970 ..0x12dc) rec B 603*4  w/fl는 A와 100% 동일, off만 다름
  [0x12dc..0x1358) 124B 미규명 (원본 보존)
  [0x1358..0x4d4a) 글리프 planar 2면×(w-1)B, 패킹 off[k+1]-off[k]=2*(w[k]-1)

핵심판단:
 - A의 off = 내부 글리프주소 → 글리프영역이 밀리면 **A의 off만 +shift**.
 - B의 블롭 [0x9f2,0x43ed)는 rec테이블 영역과 겹침 → **외부 컨테이너 소재 → B off는 불변**.
 - 신규 B엔트리는 기존 w16 엔트리의 off를 **공유**(B는 off중복 28개 선례 있음).
 - 헤더 글리프수를 갱신(렌더가 상한을 여기서 읽을 가능성).

컨테이너가 커져 원슬롯(0x4e00)을 넘으므로 game.pak 끝으로 재배치 + TOC(off/size) 갱신.
사용: py expand_titlefont.py <in.nds> <out.nds> [EXTRA]
"""
import struct, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = sys.argv[1]; OUT = sys.argv[2]
EXTRA = int(sys.argv[3]) if len(sys.argv) > 3 else 93
CONT = 663
NEWGLYPH_W = 16                      # 신규 한글 슬롯 폭(타이틀 한글=16px)
NEWGLYPH_SZ = 2*(NEWGLYPH_W-1)       # planar 2면×15 = 30B

raw = bytearray(open(SRC, 'rb').read())
fat_off = struct.unpack_from('<I', raw, 0x48)[0]
nfiles = struct.unpack_from('<I', raw, 0x4c)[0]//8
f193s = struct.unpack_from('<I', raw, fat_off+193*8)[0]
f193e = struct.unpack_from('<I', raw, fat_off+193*8+4)[0]
f194s, f194e = struct.unpack_from('<II', raw, fat_off+194*8)
toc = raw[f193s:f193e]
fat = struct.unpack_from('<I', toc, 0)[0]; nf = fat//8; sto = fat+8
nslots = (len(toc)-sto)//4

def toc_off(i):  return (struct.unpack_from('<I', toc, 4+i*8+3)[0] & 0xFFFFFF) << 8
def toc_sp(i):   return struct.unpack_from('<H', toc, 4+i*8+6)[0]
def slot_size(sp): return struct.unpack_from('<I', toc, sto+sp*4)[0] if sp < nslots else 0

pak_off = toc_off(CONT); sp = toc_sp(CONT)
C = f194s + pak_off
print('컨테이너 #%d: pak-off 0x%x, file 0x%x, sp=%d, TOC size=0x%x' % (CONT, pak_off, C, sp, slot_size(sp)))

# --- 파싱 ---
h_ver, N = struct.unpack_from('<HH', raw, C)
print('헤더: ver=%d, 글리프수 N=%d' % (h_ver, N))
assert h_ver == 2, '헤더 ver != 2'
RECA = 4
RECB = RECA + N*4
MYST = RECB + N*4
def A(k): return struct.unpack_from('<BBH', raw, C + RECA + k*4)
def B(k): return struct.unpack_from('<BBH', raw, C + RECB + k*4)
assert RECB == 0x970 and MYST == 0x12dc, '레이아웃 불일치 0x%x/0x%x' % (RECB, MYST)
# w/fl 동일성 재확인
assert all(A(k)[:2] == B(k)[:2] for k in range(N)), 'A/B의 w/fl 불일치'
GLYPH_LO = min(A(k)[2] for k in range(N))
MYST_LEN = GLYPH_LO - MYST
last = max(range(N), key=lambda k: A(k)[2])
GLYPH_HI = A(last)[2] + 2*(A(last)[0]-1)
GLYPH_LEN = GLYPH_HI - GLYPH_LO
print('레이아웃: recA@0x%x recB@0x%x myst@0x%x(%dB) glyph[0x%x..0x%x)=%dB'
      % (RECA, RECB, MYST, MYST_LEN, GLYPH_LO, GLYPH_HI, GLYPH_LEN))
assert GLYPH_LO == 0x1358 and MYST_LEN == 124

# --- 신규 레이아웃 ---
N2 = N + EXTRA
nRECA, nRECB = 4, 4 + N2*4
nMYST = nRECB + N2*4
nGLYPH_LO = nMYST + MYST_LEN
SHIFT = nGLYPH_LO - GLYPH_LO
nNEW_LO = nGLYPH_LO + GLYPH_LEN
NEWSZ = nNEW_LO + EXTRA*NEWGLYPH_SZ
print('\n신규: N=%d, recA@0x%x recB@0x%x myst@0x%x glyph@0x%x (shift=+%d=0x%x)'
      % (N2, nRECA, nRECB, nMYST, nGLYPH_LO, SHIFT, SHIFT))
print('      신규글리프 [0x%x..0x%x) = %d개 x %dB' % (nNEW_LO, NEWSZ, EXTRA, NEWGLYPH_SZ))
print('      컨테이너 크기 0x%x → 0x%x' % (GLYPH_HI, NEWSZ))
assert SHIFT == EXTRA*8, 'shift 계산 오류'
assert NEWSZ <= 0xffff, 'off(u16) 초과'

buf = bytearray(NEWSZ)
struct.pack_into('<HH', buf, 0, h_ver, N2)
# ★★2026-07-17 최종정정: B의 off는 **rec B 테이블 시작 기준**이다.
#   (검증: recB_start + B.off ≈ A.off, 차 4~19로 근접. 외부블롭도 컨테이너 절대주소도 아님.)
#   확장하면 recB_start는 EXTRA*4, 글리프는 SHIFT(=EXTRA*8) 만큼 이동한다.
#   → B.off 보정량 = SHIFT - EXTRA*4 = **EXTRA*4**.
#   실증: B불변=EXTRA*4 부족(시계 흩뿌려짐) / B+SHIFT=EXTRA*4 초과(시계 이중상).
BDELTA = SHIFT - EXTRA*4
for k in range(N):
    w, fl, off = A(k)
    struct.pack_into('<BBH', buf, nRECA + k*4, w, fl, off + SHIFT)
    bw, bfl, boff = B(k)
    struct.pack_into('<BBH', buf, nRECB + k*4, bw, bfl, boff + BDELTA)
print('      B off 보정 = SHIFT(%d) - EXTRA*4(%d) = +%d' % (SHIFT, EXTRA*4, BDELTA))
# ★신규 B: 기존 엔트리의 실측 관계를 그대로 따른다.
#   실측: recB_start + B.off = A.off + BD  (BD 최빈=19). B.off=A.off-recB_start 로 넣으면
#   BD=0이 되어 '고'처럼 신규슬롯 글자가 깨짐(실기 확정) → 같은 폭(w16) 엔트리의 최빈 BD 사용.
from collections import Counter as _C
BD = _C((RECB + B(k)[2]) - A(k)[2] for k in range(N) if A(k)[0] == NEWGLYPH_W).most_common(1)[0][0]
print('      신규 B 델타 BD = %d (기존 w%d 엔트리 최빈: recB_start+B.off = A.off + BD)' % (BD, NEWGLYPH_W))
for j in range(EXTRA):
    aoff = nNEW_LO + j*NEWGLYPH_SZ
    struct.pack_into('<BBH', buf, nRECA + (N+j)*4, NEWGLYPH_W, 2, aoff)
    struct.pack_into('<BBH', buf, nRECB + (N+j)*4, NEWGLYPH_W, 2, aoff + BD - nRECB)
# 미규명 124B + 글리프 이동
buf[nMYST:nMYST+MYST_LEN] = raw[C+MYST:C+MYST+MYST_LEN]
buf[nGLYPH_LO:nGLYPH_LO+GLYPH_LEN] = raw[C+GLYPH_LO:C+GLYPH_LO+GLYPH_LEN]
# 신규 글리프는 0(빈칸) — title_kr_patch가 페인트

# --- 검증: 새 버퍼에서 rec[0]='+' 인가 ---
def draw(b, base, w):
    S = w-1
    return [b[base+x] | (b[base+S+x] << 8) for x in range(S)]
w0, fl0, off0 = struct.unpack_from('<BBH', buf, nRECA)
cols = draw(buf, off0, w0)
plus = ''.join('#' if (cols[2] >> r) & 1 else '.' for r in range(16))
print('\n검증 rec[0] w=%d off=0x%x → 중앙컬럼 %s' % (w0, off0, plus))
assert sum(bin(c).count('1') for c in cols) > 8, '★rec[0] 글리프 손상'
# 패킹 연속성
okp = sum(1 for k in range(N2-1)
          if struct.unpack_from('<BBH', buf, nRECA+(k+1)*4)[2]
             - struct.unpack_from('<BBH', buf, nRECA+k*4)[2] == 2*(struct.unpack_from('<BBH', buf, nRECA+k*4)[0]-1))
print('검증 패킹법칙 일치 %d / %d' % (okp, N2-1))

# --- game.pak 끝 재배치 + TOC 갱신 ---
wadlen = f194e - f194s
new_pak_off = (wadlen + 0x1ff) & ~0x1ff
pad = (NEWSZ + 0x1ff) & ~0x1ff
add = (new_pak_off - wadlen) + pad
print('\n재배치: pak-off 0x%x → 0x%x, game.pak +0x%x' % (pak_off, new_pak_off, add))
assert (new_pak_off >> 8) <= 0xFFFFFF, 'TOC off 필드 초과'

ins = bytearray(add)
ins[new_pak_off-wadlen: new_pak_off-wadlen+NEWSZ] = buf
raw[f194e:f194e] = bytes(ins)
# FAT 갱신
for f in range(nfiles):
    s, e = struct.unpack_from('<II', raw, fat_off+f*8)
    if f == 194: e += add
    else:
        if s >= f194e: s += add
        if e >= f194e: e += add
    struct.pack_into('<II', raw, fat_off+f*8, s, e)
struct.pack_into('<I', raw, 0x80, struct.unpack_from('<I', raw, 0x80)[0] + add)

# TOC: #663의 off 갱신 + size 슬롯 확보
t193s = struct.unpack_from('<I', raw, fat_off+193*8)[0]
eo = t193s + 4 + CONT*8
o8 = new_pak_off >> 8
raw[eo+3] = o8 & 0xff; raw[eo+4] = (o8 >> 8) & 0xff; raw[eo+5] = (o8 >> 16) & 0xff
# size: 검증된 리패커(repack_expand_final) 방식 — 고유값으로 size테이블 재작성 + 전 sp 갱신
final_size = {}
for i in range(nf):
    s_i = struct.unpack_from('<H', raw, t193s+4+i*8+6)[0]
    final_size[i] = struct.unpack_from('<I', raw, t193s+sto+s_i*4)[0] if s_i < nslots else 0
final_size[CONT] = NEWSZ
uniq = sorted(set(final_size.values()))
print('고유 size %d개 vs 슬롯 %d개: %s' % (len(uniq), nslots, 'OK' if len(uniq) <= nslots else '★초과'))
assert len(uniq) <= nslots, '고유 size 초과'
slot_of = {sz: idx for idx, sz in enumerate(uniq)}
for idx, sz in enumerate(uniq):
    struct.pack_into('<I', raw, t193s+sto+idx*4, sz)
for idx in range(len(uniq), nslots):
    struct.pack_into('<I', raw, t193s+sto+idx*4, 0)
for i in range(nf):
    struct.pack_into('<H', raw, t193s+4+i*8+6, slot_of[final_size[i]])
print('size테이블 재작성: #%d sp=%d (size 0x%x)' % (CONT, slot_of[NEWSZ], NEWSZ))

# 카트 크기 유지: 꼬리가 전부 패딩이면 원래 크기로 트림 (repack_expand_final과 동일)
CART = len(open(SRC, 'rb').read())
if len(raw) > CART:
    tail = raw[CART:]
    if all(b in (0, 0xff) for b in tail):
        raw = raw[:CART]
        print('꼬리 패딩 0x%x B 트림 → ROM 크기 0x%x 유지' % (len(tail), CART))
    else:
        print('★경고: 꼬리에 실데이터 → ROM 0x%x (카트 0x%x 초과!)' % (len(raw), CART))

open(OUT, 'wb').write(bytes(raw))
print('\n★ wrote %s (크기 0x%x)' % (OUT, len(raw)))
print('   신규 실제 rec k=%d..%d → idx(=k+0x24) %d..%d → 코드 0x%x..0x%x'
      % (N, N2-1, N+0x24, N2-1+0x24, 0x4000 | (N+0x24), 0x4000 | (N2-1+0x24)))
print('   신규 TCB(파이프라인 기준, 헤더포함) = 0x%x' % (f194s + new_pak_off))
