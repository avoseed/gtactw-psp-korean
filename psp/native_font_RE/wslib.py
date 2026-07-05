# -*- coding: utf-8 -*-
import socket,base64,os,struct,json,time
class WS:
    def __init__(s,host="127.0.0.1",port=13709,path="/debugger"):
        s.sock=socket.create_connection((host,port),timeout=8)
        key=base64.b64encode(os.urandom(16)).decode()
        s.sock.sendall(("GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n"%(path,host,port,key)).encode())
        resp=b""
        while b"\r\n\r\n" not in resp: resp+=s.sock.recv(1)
        s.buf=b""
    def send(s,obj):
        data=json.dumps(obj).encode();hdr=bytearray([0x81]);n=len(data);mask=os.urandom(4)
        if n<126:hdr.append(0x80|n)
        elif n<65536:hdr.append(0x80|126);hdr+=struct.pack(">H",n)
        else:hdr.append(0x80|127);hdr+=struct.pack(">Q",n)
        hdr+=mask;s.sock.sendall(bytes(hdr)+bytes(b^mask[i%4] for i,b in enumerate(data)))
    def _rd(s,n):
        while len(s.buf)<n: s.buf+=s.sock.recv(16384)
        r=s.buf[:n];s.buf=s.buf[n:];return r
    def recv(s,timeout=6):
        s.sock.settimeout(timeout)
        try:
            msg=b"";op0=None
            while True:
                b0=s._rd(1)[0];fin=b0&0x80;op=b0&0x0f
                b1=s._rd(1)[0];ln=b1&0x7f
                if ln==126:ln=struct.unpack(">H",s._rd(2))[0]
                elif ln==127:ln=struct.unpack(">Q",s._rd(8))[0]
                pl=s._rd(ln)
                if op0 is None:op0=op
                msg+=pl
                if fin:break
            if op0==1: return json.loads(msg)
            return {"_binop":op0,"_raw":msg}
        except socket.timeout:return None
    def req(s,obj,want,timeout=8):
        s.send(obj);t=time.time()
        while time.time()-t<timeout:
            m=s.recv(timeout)
            if m is None:return None
            if m.get("event")==want or m.get("event")=="error":return m
        return None
