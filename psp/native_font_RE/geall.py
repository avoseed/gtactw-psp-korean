# -*- coding: utf-8 -*-
import io,sys,struct,zstandard
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
d=open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\frame.ppge","rb").read()
# 모든 zstd 프레임 매직 위치
magics=[i for i in range(len(d)-4) if d[i:i+4]==b'\x28\xb5\x2f\xfd']
print("zstd 프레임 매직 %d개 @%s"%(len(magics),[hex(m) for m in magics[:10]]))
# 전체를 다중프레임 스트림으로 해제
dctx=zstandard.ZstdDecompressor()
blocks=[]
for idx,m in enumerate(magics):
    end=magics[idx+1] if idx+1<len(magics) else len(d)
    try:
        raw=dctx.decompress(d[m:end])
    except Exception:
        try: raw=dctx.stream_reader(io.BytesIO(d[m:end])).read()
        except Exception as e: raw=b""; 
    blocks.append(raw)
    print("  블록%d @%#x comp=%d -> raw=%d"%(idx,m,end-m,len(raw)))
allraw=b"".join(blocks)
out=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\ge_all.bin"
open(out,"wb").write(allraw)
print("총 해제 %d bytes -> %s"%(len(allraw),out))
# 128KB급 블록(폰트 아틀라스 후보) 표시
for i,b in enumerate(blocks):
    if len(b)>=60000: print("  대형블록%d: %d bytes 첫16=%s"%(i,len(b),b[:16].hex()))
