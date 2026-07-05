# -*- coding: utf-8 -*-
"""melonDS GDB 스텁(RSP) 파이썬 클라이언트 — ARM9 디버깅. PSP wslib.py의 NDS판."""
import socket,time,struct

class GDB:
    def __init__(s,host="127.0.0.1",port=3333,timeout=10):
        s.sock=socket.create_connection((host,port),timeout=timeout)
        s.sock.settimeout(timeout)
        s.buf=b""
        s.noack=False
    def _cksum(s,d): return sum(d)&0xff
    def _rd(s,n):
        while len(s.buf)<n:
            c=s.sock.recv(8192)
            if not c: raise ConnectionError("closed")
            s.buf+=c
        r=s.buf[:n]; s.buf=s.buf[n:]; return r
    def _sendpkt(s,body):
        if isinstance(body,str): body=body.encode()
        pkt=b"$"+body+b"#"+("%02x"%s._cksum(body)).encode()
        s.sock.sendall(pkt)
    def _readpkt(s,timeout=10):
        s.sock.settimeout(timeout)
        # ack/nak 스킵하고 '$' 찾기
        while True:
            c=s._rd(1)
            if c==b'$': break
            # '+'/'-' ack는 무시
        body=b""
        while True:
            c=s._rd(1)
            if c==b'#': break
            body+=c
        s._rd(2)  # checksum 2자
        if not s.noack: s.sock.sendall(b'+')
        return body
    def cmd(s,c,timeout=10):
        s._sendpkt(c)
        if not s.noack:
            # stub의 '+' ack 읽기(있으면)
            pass
        return s._readpkt(timeout).decode('latin1')
    def interrupt(s,timeout=10):
        """Ctrl-C(0x03)로 halt"""
        s.sock.sendall(b'\x03')
        return s._readpkt(timeout).decode('latin1')
    def set_noack(s):
        r=s.cmd("QStartNoAckMode")
        if r=="OK": s.noack=True
        return r
    # ARM 레지스터: g는 r0-r15 + cpsr (17개 × 4바이트, hex)
    def read_regs(s):
        r=s.cmd("g")
        if not r or r[0] in ('E',): return None
        vals=[struct.unpack("<I",bytes.fromhex(r[i:i+8]))[0] for i in range(0,min(len(r),17*8),8)]
        return vals  # [r0..r15, cpsr]
    def read_reg(s,n):
        r=s.cmd("p%x"%n)
        if not r or r[0]=='E': return None
        return struct.unpack("<I",bytes.fromhex(r[:8]))[0]
    def read_mem(s,addr,length):
        out=b""
        while length>0:
            n=min(512,length)
            r=s.cmd("m%x,%x"%(addr+len(out),n))
            if not r or (len(r)==3 and r[0]=='E'): break
            out+=bytes.fromhex(r); length-=n
        return out
    def add_bp(s,addr,kind=4):
        # Z0=소프트BP, Z1=하드BP. ARM kind=4
        return s.cmd("Z1,%x,%x"%(addr,kind))
    def del_bp(s,addr,kind=4):
        return s.cmd("z1,%x,%x"%(addr,kind))
    def cont(s,timeout=30):
        s._sendpkt("c")
        return s._readpkt(timeout).decode('latin1')  # 정지시 stop reply
    def step(s,timeout=10):
        s._sendpkt("s")
        return s._readpkt(timeout).decode('latin1')
