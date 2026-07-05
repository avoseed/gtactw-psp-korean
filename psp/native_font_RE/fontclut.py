# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
allraw=open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\ge_all.bin","rb").read()
cmds_raw=allraw[:27792]; push=allraw[27792:]
TYPES={0:"INIT",1:"REGISTERS",2:"VERTICES",3:"INDICES",4:"CLUT",9:"DISPLAY",0x18:"FRAMEBUF"}
def tn(t): return "TEX%d"%(t-0x10) if 0x10<=t<=0x17 else TYPES.get(t,'?%d'%t)
N=27792//9
cmds=[(cmds_raw[i*9],)+struct.unpack_from("<II",cmds_raw,i*9+1) for i in range(N)]
# 폰트 CLUT(ptr=0x800, 흰색+알파램프) 로드 직후의 TEX0 찾기
outdir=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad"
# CLUT 8bpp 팔레트(alpha 채널만)
def get_clut(ptr,sz):
    c=push[ptr:ptr+sz]
    n=sz//4
    return np.frombuffer(c,dtype=np.uint8).reshape(n,4)  # RGBA
fontclut=get_clut(0x800,1024)
print("폰트CLUT alpha(첫16):",fontclut[:16,3].tolist())
alpha_lut=fontclut[:,3]
def unswiz8(seg,w,h):
    wb=w  # 8bpp: 1B/px
    out=np.empty(w*h,dtype=np.uint8);k=0
    for by in range(0,h,8):
        for bx in range(0,wb,16):
            for yy in range(8):
                r=(by+yy)*wb+bx
                out[r:r+16]=seg[k:k+16];k+=16
    return out.reshape(h,w)
def render(ptr,w,h,swz,name):
    seg=np.frombuffer(push[ptr:ptr+w*h],dtype=np.uint8)
    if len(seg)<w*h: return
    idx=unswiz8(seg,w,h) if swz else seg.reshape(h,w)
    a=alpha_lut[idx]
    Image.fromarray(a,"L").save(outdir+"\\"+name)
# 폰트CLUT 직후 첫 TEX0들 나열
seq=[]
last_fontclut=False
for i,(t,sz,ptr) in enumerate(cmds):
    if t==4 and ptr==0x800: last_fontclut=True
    if 0x10<=t<=0x17 and last_fontclut:
        seq.append((i,sz,ptr)); last_fontclut=False
print("폰트CLUT직후 TEX0 %d개:"%len(seq))
uniq={}
for i,sz,ptr in seq: uniq.setdefault((sz,ptr),0); uniq[(sz,ptr)]+=1
for (sz,ptr),c in sorted(uniq.items(),key=lambda x:-x[0][0])[:10]:
    print("  sz=%d ptr=%#x x%d"%(sz,ptr,c))
# 최대 텍스처(262144=512x512, 131072=512x256) 렌더
for sz,ptr in sorted(set((sz,ptr) for _,sz,ptr in seq),reverse=True)[:6]:
    if sz==262144: render(ptr,512,512,True,"font_%x_512x512_swz.png"%ptr); render(ptr,512,512,False,"font_%x_512x512_lin.png"%ptr)
    elif sz==131072: render(ptr,512,256,True,"font_%x_512x256_swz.png"%ptr); render(ptr,512,256,False,"font_%x_512x256_lin.png"%ptr)
print("렌더 완료")
