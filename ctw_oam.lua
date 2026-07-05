-- ctw_oam.lua : 대사 중 서브 OAM(스프라이트 테이블) 덤프 → 글자 스프라이트 배치 규명.
-- 글자는 서브 OBJ VRAM(0x0661B800)으로 감 → 하단화면 스프라이트. OAM이 x/크기/타일 정의.
-- 서브 OAM = 0x07000400 (128 엔트리 × 8B: attr0,attr1,attr2,fill).
-- 출력: E:\claude session\ctw_oam.log  (보이는 스프라이트만, x순 정렬)
local LOG = "E:\\claude session\\ctw_oam.log"
local function log(s) local f=io.open(LOG,"a"); if f then f:write(s.."\n"); f:close() end; print(s) end
do local f=io.open(LOG,"w"); if f then f:write("=== sub-OAM dump ===\n"); f:close() end end

local SUB_OAM = 0x07000400
-- 스프라이트 픽셀 크기표 [shape][size]
local SZ = {
  [0]={ {8,8},{16,16},{32,32},{64,64} },   -- square
  [1]={ {16,8},{32,8},{32,16},{64,32} },   -- wide
  [2]={ {8,16},{8,32},{16,32},{32,64} },   -- tall
}

local function band(v, m) return v % (m+1) end   -- v & m  (m = 2^k-1)
local function shr(v, n) return math.floor(v / (2^n)) end

local function dump_oam(tag)
  log("--- "..tag.." ---")
  local list = {}
  for i=0,127 do
    local a0 = memory.readword(SUB_OAM + i*8 + 0)
    local a1 = memory.readword(SUB_OAM + i*8 + 2)
    local a2 = memory.readword(SUB_OAM + i*8 + 4)
    local y = band(a0, 0xFF)
    local shape = band(shr(a0, 14), 3)
    local disabled = band(shr(a0, 8), 3) == 2   -- bit9:bit8=10 = disabled(non-affine)
    local x = band(a1, 0x1FF)
    local size = band(shr(a1, 14), 3)
    local tile = band(a2, 0x3FF)
    local prio = band(shr(a2, 10), 3)
    local pal = band(shr(a2, 12), 0xF)
    if a0 ~= 0 and not disabled then
      local wh = (SZ[shape] and SZ[shape][size+1]) or {0,0}
      list[#list+1] = {x=x,y=y,w=wh[1],h=wh[2],tile=tile,prio=prio,pal=pal,i=i,a0=a0,a1=a1,a2=a2}
    end
  end
  table.sort(list, function(p,q) return p.x<q.x end)
  log(string.format("visible sprites: %d", #list))
  for _,s in ipairs(list) do
    log(string.format("  oam[%3d] x=%3d y=%3d size=%dx%-2d tile=%4d prio=%d pal=%2d  (a0=%04X a1=%04X a2=%04X)",
      s.i, s.x, s.y, s.w, s.h, s.tile, s.prio, s.pal, s.a0, s.a1, s.a2))
  end
  -- 인접 스프라이트 x간격(자간) 분석
  local gaps = {}
  for k=2,#list do gaps[#gaps+1] = list[k].x - list[k-1].x end
  if #gaps>0 then log("  x-advances: "..table.concat(gaps," ")) end
end

-- 입력 없이(대사 유지) 현재 화면 OAM을 즉시 + 몇 차례 덤프
dump_oam("immediate")
local f=0
while f<200 do
  f=f+1
  emu.frameadvance()
  if (f%60)==0 then dump_oam("f="..f) end
end
dump_oam("final")
log("DONE f="..f)
