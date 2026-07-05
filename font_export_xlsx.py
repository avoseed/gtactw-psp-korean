# -*- coding: utf-8 -*-
"""현재 한글 글리프(Galmuri7 8px, 셀 10x8)를 엑셀 픽셀그리드로 내보냄.
각 글자 = 8행 x 10열 그리드, 현재 픽셀=검게 채움. 사용자가 8x8로 확장 편집.
편집 후 font_import_xlsx.py 로 읽어 커스텀 폰트로 빌드.
사용: python font_export_xlsx.py            (전체 1155자)
      python font_export_xlsx.py intro      (인트로 대사 글자만, 워크플로 테스트)
"""
import sys, json, re, struct
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Border, Side, Font, Alignment
BDF='fonts/ext/Galmuri7.bdf'
def load_bdf(p):
    g={};enc=None;bbx=None;inb=False;bmp=[]
    for line in open(p,encoding='latin1'):
        line=line.rstrip('\n')
        if line.startswith('STARTCHAR'):bmp=[];enc=None;bbx=None
        elif line.startswith('ENCODING'):enc=int(line.split()[1])
        elif line.startswith('BBX'):bbx=list(map(int,line.split()[1:]))
        elif line.startswith('BITMAP'):inb=True;bmp=[]
        elif line.startswith('ENDCHAR'):
            inb=False
            if enc is not None and bbx:g[enc]=(bbx,bmp)
        elif inb:bmp.append(line.strip())
    return g
BD=load_bdf(BDF)
def cols(ch,w=10):
    o=ord(ch);c=[0]*w
    if o in BD:
        (bw,bh,bx,by),bmp=BD[o]
        for ry,row in enumerate(bmp):
            if ry>=8:break
            v=int(row,16);nb=len(row)*4
            for cx in range(min(bw,w)):
                if (v>>(nb-1-cx))&1:c[cx]|=1<<ry
    return c
# 사용 글자 수집
tr=json.load(open('translations.json',encoding='utf-8'))
cmap=json.load(open('nds_container_map.json'))
TOK=re.compile(r'<([0-9a-fA-F]{2,4})>')
def toks(v):
    out=[];i=0
    while i<len(v):
        m=TOK.match(v,i)
        if m:i=m.end()
        else:out.append(v[i]);i+=1
    return out
intro_only = len(sys.argv)>1 and sys.argv[1]=='intro'
kor=[]
seen=set()
items=list(cmap.items())
if intro_only: items=[(k,v) for k,v in items if k=='36']  # json36=인트로
for ji,info in items:
    if ji not in tr:continue
    sm=info.get('strmap');nstr=int(info['nstr'])
    for si in range(nstr):
        jsi=sm.get(str(si),si) if sm else si
        for val in toks(tr[ji].get(str(jsi),'')):
            o=ord(val)
            if o>=0x80 and val not in seen:seen.add(val);kor.append(val)
kor.sort()
print('glyphs:',len(kor),'(intro)' if intro_only else '(all)')
# 엑셀 작성
wb=Workbook();ws=wb.active;ws.title='hangul'
BLACK=PatternFill('solid',fgColor='000000')
HDR=PatternFill('solid',fgColor='FFF200')
thin=Side(style='thin',color='CCCCCC')
bd=Border(left=thin,right=thin,top=thin,bottom=thin)
PER_ROW=8  # 한 줄에 글자 8개
BW=11; BH=11  # 블록 폭11(라벨+10칸+갭) 높이11(라벨+8행+갭)
for i in range(1,200): ws.column_dimensions[chr(64+i) if i<=26 else 'A'].width=3
# 열폭 일괄(간단히 최대 열까지)
from openpyxl.utils import get_column_letter
maxcol=PER_ROW*BW+2
for c in range(1,maxcol+1): ws.column_dimensions[get_column_letter(c)].width=2.6
for k,ch in enumerate(kor):
    br=(k//PER_ROW); bc=(k%PER_ROW)
    r0=br*BH+1; c0=bc*BW+1
    # 라벨
    lab=ws.cell(r0,c0,ch); lab.font=Font(bold=True,size=12); lab.alignment=Alignment(horizontal='center')
    ws.cell(r0,c0+1,'U+%04X'%ord(ch)).font=Font(size=8,color='888888')
    cs=cols(ch,10)
    for y in range(8):
        ws.row_dimensions[r0+1+y].height=15
        for x in range(10):
            cell=ws.cell(r0+1+y,c0+x)
            cell.border=bd
            if (cs[x]>>y)&1: cell.fill=BLACK
out='font_edit.xlsx' if not intro_only else 'font_edit_intro.xlsx'
wb.save(out)
print('saved',out,'-- 칸을 채워(검게) 8x8로 확장 후 알려주세요')
