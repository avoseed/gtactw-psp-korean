-- ctw_dataflow.lua : 타일버퍼를 읽는 각 PC가 어디로 쓰는지(r1=dest) 추적.
-- 검증된 registerread만 사용. 타일버퍼 읽기 콜백 시점에 r1(목적지)·읽기주소를 캡처.
-- 목표: memcpy(0x02137914) 등의 dest = 밴드 주소 → 8→5 압축 언팩 지점 좁히기.
-- 출력: E:\claude session\ctw_dataflow.log
local LOG = "E:\\claude session\\ctw_dataflow.log"
local RAM_LO, RAM_HI = 0x02000000, 0x023FFFFF
local HDR = 0x06FD0002
local DATA_LEN = 0x5400
local function log(s) local f=io.open(LOG,"a"); if f then f:write(s.."\n"); f:close() end; print(s) end
do local f=io.open(LOG,"w"); if f then f:write("=== dataflow ===\n"); f:close() end end
local function reg(n) local ok,v=pcall(memory.getregister,n); if ok and v then return v end return nil end
local function getpc() return reg("arm9.pc") or reg("arm9.r15") or 0 end

local function find_font()
  for a=RAM_LO,RAM_HI-8,4 do
    if memory.readdword(a)==HDR and memory.readbyte(a+4)<=40 then return a end
  end
end

-- phase1: 글리프 읽기 콜백에서 blitter일 때 r12(타일버퍼) 범위 학습
local BLO,BHI = 0x02000C00,0x02001600
local ipmin,ipmax,ips = nil,nil,0
local function on_glyph(addr,size)
  local pc=getpc()
  if pc>=BLO and pc<=BHI then
    local ip=reg("arm9.r12") or 0
    if ip>=RAM_LO and ip<=RAM_HI then
      if not ipmin or ip<ipmin then ipmin=ip end
      if not ipmax or ip>ipmax then ipmax=ip end
      ips=ips+1
    end
  end
end

-- phase2: 타일버퍼 읽기 콜백에서 (pc, r0,r1,r2) 캡처 → dest 추적
-- pc별로: 호출수, dest(r1) 최빈 버킷, 예시 (src=readaddr, dst=r1, cnt=r2)
local info = {}  -- pc -> {c, ex_addr, r0,r1,r2,r3}
local total = 0
local function on_buf(addr,size)
  local pc=getpc()
  if pc>=BLO and pc<=BHI then return end
  total=total+1
  local e=info[pc]
  if not e then
    e={c=0}; info[pc]=e
    e.r0=reg("arm9.r0"); e.r1=reg("arm9.r1"); e.r2=reg("arm9.r2"); e.r3=reg("arm9.r3")
    e.ex=addr
  end
  e.c=e.c+1
end

local function dump()
  local arr={}
  for pc,e in pairs(info) do arr[#arr+1]={pc=pc,e=e} end
  table.sort(arr,function(x,y) return x.e.c>y.e.c end)
  log(string.format("--- tilebuf readers total=%d uniquePC=%d (ip=[%08X..%08X]) ---",
    total, #arr, ipmin or 0, ipmax or 0))
  for i=1,math.min(#arr,16) do
    local pc=arr[i].pc; local e=arr[i].e
    log(string.format("PC=%08X reads=%d  @entry r0=%08X r1=%08X r2=%08X r3=%08X  ex_readaddr=%08X",
      pc, e.c, e.r0 or 0, e.r1 or 0, e.r2 or 0, e.r3 or 0, e.ex or 0))
  end
end

local fb,glyph_at,phase,buf_at,buf_len=nil,nil,1,nil,nil
local f=0
while f<16000 do
  f=f+1
  if (f%12)==0 then pcall(joypad.set,1,{A=true}) end
  emu.frameadvance()
  if not fb then
    if (f%90)==0 then
      fb=find_font()
      if fb then
        local ng=memory.readword(fb+2); glyph_at=fb+4+ng*4
        memory.registerread(glyph_at,DATA_LEN,on_glyph)
        log(string.format("font @%08X glyph_at %08X",fb,glyph_at))
      end
    end
  elseif phase==1 then
    if ips>=200 and ipmin and ipmax then
      memory.registerread(glyph_at,DATA_LEN,nil)
      buf_at=ipmin-0x40; buf_len=(ipmax-ipmin)+0x80
      if buf_len>0x6000 then buf_at=ipmin; buf_len=0x6000 end
      memory.registerread(buf_at,buf_len,on_buf)
      phase=2
      log(string.format("PH2 buf %08X len %X (ips=%d)",buf_at,buf_len,ips))
    end
  else
    if (f%180)==0 then dump() end
    if total>5000 then break end
  end
  gui.text(2,2,string.format("f=%d ph=%d font=%s ips=%d tot=%d",f,phase,fb and "Y" or "n",ips,total))
end
if glyph_at then pcall(memory.registerread,glyph_at,DATA_LEN,nil) end
if buf_at then pcall(memory.registerread,buf_at,buf_len,nil) end
dump()
log(string.format("DONE f=%d phase=%d total=%d",f,phase,total))
