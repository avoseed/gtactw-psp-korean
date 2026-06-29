-- ctw_cmap_probe.lua : validate the discovered cmap by reading live RAM.
-- The blit does: r1 = *(0x02000C60); rec = r1[code & 0x3FFF];
--   glyphptr = r1 + (rec>>16);  width = rec & 0xff;  flags bits 0x100/0x200.
local LOG = "E:\\claude session\\ctw_cmap.log"
local function log(s) local f=io.open(LOG,"a"); if f then f:write(s.."\n"); f:close() end; print(s) end
do local f=io.open(LOG,"w"); if f then f:write("=== cmap probe ===\n"); f:close() end end

local gptr = 0x02000C60               -- literal slot loaded by ldr r1,[pc,#-0x7c] @0x02000CD4
local base = memory.readdword(gptr)
log(string.format("global @0x%08X = 0x%08X  (cmap/font base)", gptr, base))
-- also show what the font-base scan matched
log(string.format("dword@base = 0x%08X  (table[0])", memory.readdword(base)))

local codes = {0x4153,0x0119,0x016b,0x40d4,0x40e2,0x00e8,0x41cb,0x40e6,0x44cd,
               0x40e0,0x40dc,0x40eb,0x40e4,0x419e,0x4177,0x40d0,0x0172}
local known = {[0x4153]=780,[0x0119]=781,[0x016b]=167,[0x40d4]=470,[0x40e2]=238,
  [0x00e8]=187,[0x41cb]=253,[0x40e6]=326,[0x44cd]=315,[0x40e0]=321,[0x40dc]=194,
  [0x40eb]=565,[0x40e4]=342,[0x419e]=176,[0x4177]=231,[0x40d0]=186,[0x0172]=328}

for _, c in ipairs(codes) do
  local idx = c % 0x4000
  local rec = memory.readdword(base + idx*4)
  local off = math.floor(rec / 65536)
  local width = rec % 256
  local flags = math.floor(rec / 256) % 256
  log(string.format("code 0x%04X idx 0x%04X rec=0x%08X off=0x%04X w=%2d fl=0x%02X handoff_idx=%d",
      c, idx, rec, off, width, flags, known[c]))
end
log("=== done ===")
