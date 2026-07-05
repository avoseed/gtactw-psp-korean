import json, sys, os
BASE=r"E:\claude session"
eu=json.load(open(os.path.join(BASE,"gxt_EU.json"),encoding="utf-8"))
def dec(sym):
    out=[]
    for c in sym:
        if c==10: out.append("\\n")
        elif c==0x20: out.append(" ")
        elif 0x21<=c<0x7f: out.append(chr(c))
        elif c>=0xff00: out.append("<%04x>"%c)
        elif c==0xfefe: out.append("<fefe>")
        elif c>=0xfe00: out.append("<%04x>"%c)
        else: out.append("<%04x>"%c)
    return "".join(out)
lo=int(sys.argv[1]); hi=int(sys.argv[2])
for ci in range(lo,hi+1):
    if ci>=len(eu): break
    c=eu[ci]
    print("### CONTAINER %d  (nstr=%d)"%(ci,c["nstr"]))
    for i,s in enumerate(c["strings"]):
        print("[%d] %s"%(i,dec(s)))
    print()
