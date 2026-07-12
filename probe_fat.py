# -*- coding: utf-8 -*-
"""NDS FAT 구조 + game.pak(194) 이후 파일 배치 확인. ROM재빌드 준비."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
print('ROM 크기 0x%x (%d)'%(len(raw),len(raw)))
# NDS 헤더 주요필드
hdr={
 'arm9_rom_off':0x20,'arm9_entry':0x24,'arm9_ram':0x28,'arm9_size':0x2c,
 'arm7_rom_off':0x30,'arm7_size':0x3c,
 'fnt_off':0x40,'fnt_size':0x44,'fat_off':0x48,'fat_size':0x4c,
 'ov9_off':0x50,'ov9_size':0x54,'ov7_off':0x58,'ov7_size':0x5c,
 'rom_size_used':0x80,'rom_hdr_size':0x84,
}
V={k:struct.unpack_from('<I',raw,o)[0] for k,o in hdr.items()}
for k,v in V.items(): print('  %-16s 0x%x'%(k,v))
fat_off=V['fat_off']; fat_size=V['fat_size']; nfiles=fat_size//8
print('총 파일수 %d'%nfiles)
# 파일 배치: 오프셋 순 정렬
files=[]
for f in range(nfiles):
    s=struct.unpack_from('<I',raw,fat_off+f*8)[0]
    e=struct.unpack_from('<I',raw,fat_off+f*8+4)[0]
    files.append((f,s,e))
byoff=sorted(files,key=lambda x:x[1])
# 194 위치
f194=[x for x in files if x[0]==194][0]
print('파일#194: 0x%x~0x%x'%(f194[1],f194[2]))
# 194 뒤(오프셋상) 파일들
idx=byoff.index(f194)
print('오프셋순 194 위치 %d/%d'%(idx,nfiles))
print('194 직후 파일들(오프셋순 5개):')
for x in byoff[idx+1:idx+6]:
    print('  #%d 0x%x~0x%x'%(x[0],x[1],x[2]))
print('194 직전 파일:', '#%d 0x%x~0x%x'%(byoff[idx-1][0],byoff[idx-1][1],byoff[idx-1][2]))
# 194 끝~다음파일 시작 갭(정렬)
nxt=byoff[idx+1]
print('194끝 0x%x, 다음파일시작 0x%x, 갭 %d'%(f194[2],nxt[1],nxt[1]-f194[2]))
# 마지막 파일 끝 = ROM 데이터 끝
last=byoff[-1]
print('오프셋 최대 파일: #%d 끝 0x%x (ROM크기 0x%x)'%(last[0],last[2],len(raw)))
# 파일 데이터가 오프셋순 연속인가(겹침/역전 확인)
overlaps=0
for i in range(1,len(byoff)):
    if byoff[i][1]<byoff[i-1][2]: overlaps+=1
print('겹침 파일쌍 %d (0이어야 정상)'%overlaps)
