import struct, subprocess, sys
raw = open("gtactw_jp.nds","rb").read()
u=lambda o:struct.unpack_from("<I",raw,o)[0]
ovt=u(0x50)
# pick ov050: its base + a deep offset where content is unique
i=50
base=struct.unpack_from("<I",raw,ovt+i*32+4)[0]
data=open("ov/ov%03d.bin"%i,"rb").read()
fo=0x900
ram=base+fo
blob=data[fo:fo+32].hex()
print("synthetic: ov%03d ram=0x%08x bytes=%s"%(i,ram,blob))
print(subprocess.run([sys.executable,"disasm.py","matchbytes","0x%x"%ram,blob],capture_output=True,text=True).stdout)
