-- ctw_oam2.lua : 대사 스프라이트 OAM + 어파인매트릭스 + OBJ모자이크 덤프
-- {5,6,7}드롭 원인 규명: 어파인 가로스케일? 모자이크? 스프라이트 겹침(자간)?
local LOG="E:\claude session\ctw_oam2.log"
local function log(s) local f=io.open(LOG,"a"); if f then f:write(s.."\n"); f:close() end; print(s) end
do local f=io.open(LOG,"w"); if f then f:write("=== OAM+affine+mosaic ===\n"); f:close() end end
local function band(v,m) return v%(m+1) end
local function shr(v,n) return math.floor(v/(2^n)) end
local SZ={[0]={{8,8},{16,16},{32,32},{64,64}},[1]={{16,8},{32,8},{32,16},{64,32}},[2]={{8,16},{8,32},{16,32},{32,64}}}
local function s16(v) if v>=0x8000 then return v-0x10000 end return v end

local function dump(tag, OAM, MOSAIC_REG)
  log("--- "..tag.." OAM="..string.format("%08X",OAM).." ---")
  -- OBJ 모자이크(MOSAIC reg bits 8-15 = OBJ H/V mosaic)
  local mos=memory.readword(MOSAIC_REG)
  log(string.format("  MOSAIC reg=%04X objH=%d objV=%d", mos, band(shr(mos,8),0xF), band(shr(mos,12),0xF)))
  local list={}
  for i=0,127 do
    local a0=memory.readword(OAM+i*8+0)
    local a1=memory.readword(OAM+i*8+2)
    local a2=memory.readword(OAM+i*8+4)
    local y=band(a0,0xFF)
    local affine=band(shr(a0,8),1)==1        -- bit8: rotation/scaling
    local dbl_dis=band(shr(a0,9),1)           -- bit9: affine면 double-size, 아니면 disable
    local mosbit=band(shr(a0,12),1)           -- bit12: mosaic
    local shape=band(shr(a0,14),3)
    local x=band(a1,0x1FF)
    local affidx=band(shr(a1,9),0x1F)         -- 어파인 매트릭스 인덱스
    local size=band(shr(a1,14),3)
    local tile=band(a2,0x3FF)
    local visible = a0~=0 and (affine or dbl_dis==0)
    if visible and y<192 then
      local wh=(SZ[shape] and SZ[shape][size+1]) or {0,0}
      local e={i=i,x=x,y=y,w=wh[1],h=wh[2],tile=tile,affine=affine,affidx=affidx,mos=mosbit,dbl=dbl_dis}
      list[#list+1]=e
    end
  end
  table.sort(list,function(p,q) return p.x<q.x end)
  log("  visible sprites: "..#list)
  for _,s in ipairs(list) do
    local aff=""
    if s.affine then
      -- 어파인 매트릭스: OAM + affidx*32 + {3,11,19,27}의 attr(2바이트)=PA,PB,PC,PD
      local PA=s16(memory.readword(OAM+s.affidx*32+0x06))
      local PB=s16(memory.readword(OAM+s.affidx*32+0x0E))
      local PC=s16(memory.readword(OAM+s.affidx*32+0x16))
      local PD=s16(memory.readword(OAM+s.affidx*32+0x1E))
      aff=string.format(" AFFINE idx=%d PA=%d PB=%d PC=%d PD=%d (PA/256=%.3f)", s.affidx,PA,PB,PC,PD, PA/256)
    end
    log(string.format("  oam[%3d] x=%3d y=%3d %dx%-2d tile=%4d mos=%d dbl=%d%s",
      s.i,s.x,s.y,s.w,s.h,s.tile,s.mos,s.dbl,aff))
  end
  local g={}
  for k=2,#list do g[#g+1]=list[k].x-list[k-1].x end
  if #g>0 then log("  x-advances(자간): "..table.concat(g," ")) end
end

-- 메인(0x07000000)+서브(0x07000400) 둘 다. MOSAIC: main=0x0400004C, sub=0x0400104C
log("[프레임 0]")
dump("MAIN",0x07000000,0x0400004C)
dump("SUB", 0x07000400,0x0400104C)
local f=0
while f<600 do
  f=f+1; emu.frameadvance()
  if f==120 or f==300 or f==500 then
    log("[프레임 "..f.."]")
    dump("MAIN",0x07000000,0x0400004C)
    dump("SUB", 0x07000400,0x0400104C)
  end
end
log("완료")
