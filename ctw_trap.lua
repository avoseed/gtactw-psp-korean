-- ctw_trap.lua  : pin the GTA:CTW (JP) dialogue glyph-render loop in DeSmuME.
-- Strategy: locate gtafontjp.bin in RAM by its header (u16 type=2, u16 nGlyphs=1789),
-- then set a READ watch on its glyph-pixel data. The ONLY CPU code that reads glyph
-- pixels is the render/blit loop -> log the reading PC. Mapping PC->overlay/arm9 (via
-- disasm.py pc2loc) gives the exact routine, including the {5,6,7} column-drop.
--
-- Output: writes E:\claude session\ctw_render_pc.log with unique PCs + read addresses.
-- Run: load the ROM, get any dialogue text on screen, then load this script.

local LOGPATH = "E:\\claude session\\ctw_render_pc.log"
local RAM_LO, RAM_HI = 0x02000000, 0x023FFFFF
local NGLYPHS = 1789

local function log(s)
  local f = io.open(LOGPATH, "a"); if f then f:write(s .. "\n"); f:close() end
  print(s)
end

-- header dword: 02 00 FD 06  == LE u32 0x06FD0002  (type=2, nGlyphs=0x06FD=1789)
local HDR = 0x06FD0002
local function find_font_base()
  for a = RAM_LO, RAM_HI - 8, 4 do
    if memory.readdword(a) == HDR then
      local w0 = memory.readbyte(a + 4)        -- first record width, sane = small
      if w0 <= 40 then return a end
    end
  end
  return nil
end

log("=== ctw_trap start ===")
local fb = find_font_base()
if not fb then
  log("font base NOT found in RAM yet. Make sure a screen with dialogue/text is up,")
  log("then reload this script. (Font is loaded on demand.)")
  return
end
log(string.format("font base = 0x%08X", fb))

-- glyph-pixel data begins after header(4) + records(nGlyphs*4).
local ng = memory.readword(fb + 2)            -- = 1789
local data_start = fb + 4 + ng * 4            -- = fb + 0x1bf8
-- glyph-data extent measured from ROM = 0x5364; round up.
local DATA_LEN = 0x5400
log(string.format("nglyphs=%d  records 0x%08X  glyph-data 0x%08X..0x%08X",
    ng, fb+4, data_start, data_start + DATA_LEN))

-- read register helper (try common DeSmuME names)
local function getpc()
  local ok, v
  ok, v = pcall(memory.getregister, "arm9.pc");  if ok and v then return v end
  ok, v = pcall(memory.getregister, "arm9.r15"); if ok and v then return v end
  return 0
end

local seen = {}        -- pc -> count
local samples = {}     -- pc -> example read addr
local hits = 0

local function on_read(addr, size)
  local pc = getpc()
  -- thumb PC reads as next instr; record raw, we adjust in analysis
  if not seen[pc] then seen[pc] = 0; samples[pc] = addr end
  seen[pc] = seen[pc] + 1
  hits = hits + 1
end

-- Watch the WHOLE glyph-pixel region: every visible glyph's pixels are read here by
-- the blit, and nothing else reads this region (widths live in the records, not here).
local WATCH_AT, WATCH_LEN = data_start, DATA_LEN
memory.registerread(WATCH_AT, WATCH_LEN, on_read)
log(string.format("read-watch set @0x%08X len 0x%X. Letting it run...", WATCH_AT, WATCH_LEN))

-- run frames so dialogue renders, then dump. Font pixels are read only WHILE text is
-- (re)drawing (typewriter / box-open). Trigger a dialogue line to appear/advance now.
local FRAMES = 600   -- ~10s
for i = 1, FRAMES do
  emu.frameadvance()
  gui.text(4, 4, string.format("TRAP running %d/%d  hits=%d (advance/redraw dialogue!)", i, FRAMES, hits))
end

-- unregister & report
memory.registerread(WATCH_AT, WATCH_LEN, nil)
log(string.format("total reads=%d  unique PCs=%d", hits, (function() local n=0 for _ in pairs(seen) do n=n+1 end return n end)()))
if hits == 0 then
  log("NO HITS: the font pixels were not read during the run. Re-run this script while a")
  log("dialogue line is actively appearing/advancing (typewriter), or open a new line.")
end
-- sort by count desc
local arr = {}
for pc, c in pairs(seen) do arr[#arr+1] = {pc=pc, c=c, a=samples[pc]} end
table.sort(arr, function(x,y) return x.c > y.c end)
log("--- top reading PCs (render-loop candidates) ---")
for i = 1, math.min(#arr, 20) do
  local pc = arr[i].pc
  -- dump 64 bytes around the PC so disasm.py can uniquely identify the swapped overlay
  local b = {}
  for k = 0, 63 do b[#b+1] = string.format("%02x", memory.readbyte((pc - 0x20) + k)) end
  log(string.format("PC=0x%08X  reads=%d  example_readaddr=0x%08X  bytes@0x%08X=%s",
      pc, arr[i].c, arr[i].a, pc - 0x20, table.concat(b)))
end
log("=== ctw_trap done ===")
