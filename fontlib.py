# shared helpers
import ndspy.rom, struct
def load():
    rom=ndspy.rom.NintendoDSRom.fromFile('gtactw_jp.nds')
    toc=bytes(rom.files[193]); wad=bytes(rom.files[194])
    fat=struct.unpack_from('<I',toc,0)[0]; nf=fat//8; sto=fat+8
    return rom,toc,wad,fat,nf,sto
def jk(s):
    if isinstance(s,str): s=s.encode()
    h=0
    for c in s.upper():
        h=(h+c)&0xFFFFFFFF;h=(h+(h<<10))&0xFFFFFFFF;h^=(h>>6)
    h=(h+(h<<3))&0xFFFFFFFF;h^=(h>>11);h=(h+(h<<15))&0xFFFFFFFF
    return h&0xFFFFFF
def toc_info(toc,sto,i):
    eo=4+i*8;off=(struct.unpack_from('<I',toc,eo+3)[0]&0xFFFFFF)<<8
    sp=struct.unpack_from('<H',toc,eo+6)[0]<<2
    return off,struct.unpack_from('<I',toc,sto+sp)[0]
def idmap(toc,nf):
    return {struct.unpack_from('<I',toc,4+i*8)[0]&0xFFFFFF:i for i in range(nf)}
