# -*- coding: utf-8 -*-
"""편집한 엑셀 픽셀그리드 -> custom_glyphs.json ({ch:[10 col bytes]}).
채워진(검은) 칸 = 픽셀 on. 블록 레이아웃은 export와 동일(PER_ROW=8,BW=11,BH=11).
사용: python font_import_xlsx.py [font_edit.xlsx]"""
import sys, json
from openpyxl import load_workbook
F=sys.argv[1] if len(sys.argv)>1 else 'font_edit.xlsx'
PER_ROW=8; BW=11; BH=11
wb=load_workbook(F)
ws=wb.active
def filled(cell):
    f=cell.fill
    if f is None or f.patternType!='solid': return False   # 무채움=off
    rgb=str(f.fgColor.rgb) if (f.fgColor and f.fgColor.rgb) else '00000000'
    # solid 채움이면 on. 단 흰색 채움은 off(지우개용).
    return rgb not in ('FFFFFFFF','FFFFFF','00FFFFFF')
out={}
k=0
while True:
    br=k//PER_ROW; bc=k%PER_ROW
    r0=br*BH+1; c0=bc*BW+1
    lab=ws.cell(r0,c0).value
    if lab is None:
        # 이 줄 첫 블록이 비면 종료(끝)
        if bc==0: break
        k+=1; continue
    ch=str(lab)[0]
    cols=[0]*10
    for y in range(8):
        for x in range(10):
            if filled(ws.cell(r0+1+y,c0+x)): cols[x]|=1<<y
    out[ch]=cols
    k+=1
    if k>20000: break
json.dump(out,open('custom_glyphs.json','w',encoding='utf-8'),ensure_ascii=False)
print('imported %d glyphs -> custom_glyphs.json'%len(out))
