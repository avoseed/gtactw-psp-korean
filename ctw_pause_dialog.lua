-- ctw_pause_dialog.lua : 부팅→세이브슬롯→인트로를 자동 진행하다가
-- '대사 글리프가 렌더되는 순간' 에뮬레이터를 정지(emu.pause)시킨다.
-- 목적: 패치된 슬롯 470('가')이 화면에 떠 있는 프레임에서 멈춰 스크린샷으로 육안 확인.
-- 사용: ROM(KRPOC2) 콜드부팅(Ctrl+R) 후 이 스크립트 Run.

local RAM_LO, RAM_HI = 0x02000000, 0x023FFFFF
local HDR = 0x06FD0002
local DATA_LEN = 0x5400

local function find_font_base()
  for a = RAM_LO, RAM_HI - 8, 4 do
    if memory.readdword(a) == HDR and memory.readbyte(a+4) <= 40 then return a end
  end
  return nil
end

local function tap(x,y,hold)
  for i=1,(hold or 6) do pcall(stylus.set,{x=x,y=y,touch=true}); emu.frameadvance() end
  pcall(stylus.set,{x=x,y=y,touch=false}); emu.frameadvance()
end

local reads = 0          -- 누적
local frame_reads = 0    -- 이번 프레임 글리프 읽기 수 (대사 밀집 렌더 감지용)
local function on_read(addr, size) reads = reads + 1; frame_reads = frame_reads + 1 end

-- 1) 부팅 직후 열려있을 수 있는 다이얼로그 A로 정리
for i=1,40 do if i%6==0 then pcall(joypad.set,1,{A=true}) end emu.frameadvance() end
-- 2) 세이브슬롯 탭 (하단 화면 좌표)
tap(60,70,8); for i=1,20 do emu.frameadvance() end
tap(60,70,8); for i=1,20 do emu.frameadvance() end
tap(128,90,8); for i=1,20 do emu.frameadvance() end

-- 3) 폰트가 RAM에 올라올 때까지 A 연타하며 진행
-- BURST: 한 프레임에 글리프가 이만큼 많이 읽히면 = 긴 대사 한 줄 렌더(아버지 대사 ~2245 reads).
-- 짧은 "セーブ中..." 저장 알림은 글자 수가 적어 이 임계 아래 → 오탐 회피.
local BURST = 120
local fb, watch = nil, nil
local f = 0
while f < 8000 do
  f = f + 1
  if f % 12 == 0 then pcall(joypad.set, 1, {A=true}) end
  frame_reads = 0
  emu.frameadvance()
  if not fb and f % 60 == 0 then
    fb = find_font_base()
    if fb then
      local ng = memory.readword(fb+2)
      watch = fb + 4 + ng*4
      memory.registerread(watch, DATA_LEN, on_read)
    end
  end
  -- 대사 밀집 렌더 프레임을 만나면: 글리프는 버퍼에 그려졌고 화면 합성은 다음 프레임(들).
  -- A를 더 누르지 않고 몇 프레임 진행해 합성된 텍스트가 화면에 뜨게 한 뒤 정지.
  if fb and frame_reads > BURST then
    if watch then memory.registerread(watch, DATA_LEN, nil) end
    for i=1,5 do emu.frameadvance() end   -- 버퍼→밴드 합성이 화면에 반영되도록
    gui.text(2,2,"PAUSED dialogue f="..f.." burst="..frame_reads.." total="..reads)
    print("PAUSED dialogue f="..f.." burst="..frame_reads.." total="..reads)
    emu.pause()
    return
  end
  gui.text(2,2,"drive f="..f.." font="..(fb and "Y" or "n").." fr="..frame_reads.." tot="..reads)
end
print("reached frame cap without dialogue burst; reads="..reads)
