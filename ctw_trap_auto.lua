-- ctw_trap_auto.lua : self-driving render-loop trap for GTA:CTW (JP) in DeSmuME.
-- Combines: (1) auto input to blow through logos/menus/cutscene, (2) polling for the
-- font in RAM, (3) read-watch on glyph pixels -> logs render-loop PC continuously.
-- Load this ONCE after the ROM is open; it does everything else hands-free.

local LOGPATH = "E:\\claude session\\ctw_render_pc.log"
local RAM_LO, RAM_HI = 0x02000000, 0x023FFFFF
local HDR = 0x06FD0002          -- font header: type=2,nGlyphs=1789
local DATA_LEN = 0x5400         -- glyph-pixel region size (measured from ROM)

local function log(s)
  local f = io.open(LOGPATH, "a"); if f then f:write(s.."\n"); f:close() end; print(s)
end
-- fresh log
do local f=io.open(LOGPATH,"w"); if f then f:write("=== ctw_trap_auto ===\n"); f:close() end end

local function find_font_base()
  for a = RAM_LO, RAM_HI - 8, 4 do
    if memory.readdword(a) == HDR and memory.readbyte(a+4) <= 40 then return a end
  end
  return nil
end

local function getpc()
  local ok, v
  ok, v = pcall(memory.getregister, "arm9.pc");  if ok and v and v ~= 0 then return v end
  ok, v = pcall(memory.getregister, "arm9.r15"); if ok and v then return v end
  return 0
end

local seen, samples, hits = {}, {}, 0
local function on_read(addr, size)
  local pc = getpc()
  if not seen[pc] then seen[pc] = 0; samples[pc] = addr end
  seen[pc] = seen[pc] + 1; hits = hits + 1
end

local function dump_report()
  local arr = {}
  for pc, c in pairs(seen) do arr[#arr+1] = {pc=pc, c=c, a=samples[pc]} end
  table.sort(arr, function(x,y) return x.c > y.c end)
  local f = io.open(LOGPATH, "w"); if not f then return end
  f:write("=== ctw_trap_auto report ===\n")
  f:write(string.format("total reads=%d unique PCs=%d\n", hits, #arr))
  f:write("--- top reading PCs (render-loop candidates) ---\n")
  for i = 1, math.min(#arr, 20) do
    local pc = arr[i].pc
    local b = {}
    for k = 0, 63 do b[#b+1] = string.format("%02x", memory.readbyte((pc-0x20)+k)) end
    f:write(string.format("PC=0x%08X  reads=%d  example_readaddr=0x%08X  bytes@0x%08X=%s\n",
            pc, arr[i].c, arr[i].a, pc-0x20, table.concat(b)))
  end
  f:close()
end

-- ---- main loop: auto-advance + poll for font + trap ----
local fb = nil
local watch_at = nil
local f = 0
local MAXF = 12000     -- ~200s safety cap
local btn_cycle = {"A","A","A","A","A","A"}  -- pure A: select slot + confirm default (はい)

log("auto-trap running: mashing start/A, polling for font...")
while f < MAXF do
  f = f + 1
  -- auto input every 12 frames (alternate buttons); ease off once trapping
  if (f % 12) == 0 then
    local t = {}
    t[btn_cycle[(math.floor(f/12) % #btn_cycle) + 1]] = true
    pcall(joypad.set, 1, t)
  end
  emu.frameadvance()

  if not fb then
    if (f % 90) == 0 then            -- poll every ~1.5s (scan is heavy)
      fb = find_font_base()
      if fb then
        local ng = memory.readword(fb+2)
        watch_at = fb + 4 + ng*4
        memory.registerread(watch_at, DATA_LEN, on_read)
        log(string.format("font @0x%08X  watch glyph-data 0x%08X len 0x%X", fb, watch_at, DATA_LEN))
      end
    end
  else
    if (f % 120) == 0 then dump_report() end       -- periodic flush
    if hits > 4000 then log("enough hits, stopping early"); break end
  end
  gui.text(2, 2, string.format("auto f=%d font=%s hits=%d", f, fb and "Y" or "n", hits))
end

if watch_at then memory.registerread(watch_at, DATA_LEN, nil) end
dump_report()
log(string.format("DONE f=%d hits=%d (see %s)", f, hits, LOGPATH))
if hits == 0 then
  log("NO HITS. Font never read while watching. The mash may have skipped all dialogue;")
  log("reload script and let a dialogue line play, or use manual ctw_trap.lua.")
end
