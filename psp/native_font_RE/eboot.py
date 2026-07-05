# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
print("magic=%r size=%d"%(d[:4],len(d)))
if d[:4]==b'\x7fELF':
    e_type,e_mach=struct.unpack_from("<HH",d,16)
    e_entry,e_phoff,e_shoff=struct.unpack_from("<III",d,24)
    e_phentsz,e_phnum=struct.unpack_from("<HH",d,42)
    print("ELF type=%d mach=%d(MIPS=8) entry=%#x phoff=%#x phnum=%d"%(e_type,e_mach,e_entry,e_phoff,e_phnum))
    for i in range(e_phnum):
        p_type,p_off,p_vaddr,p_paddr,p_filesz,p_memsz=struct.unpack_from("<IIIIII",d,e_phoff+i*e_phentsz)
        print("  PH%d type=%d off=%#x vaddr=%#x filesz=%#x memsz=%#x"%(i,p_type,p_off,p_vaddr,p_filesz,p_memsz))
