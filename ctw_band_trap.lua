-- ctw_band_trap.lua : trap the DOWNSTREAM copy/scale loop that drops src cols {5,6,7}.
-- Strategy (uses only primitives already proven in ctw_trap_auto.lua):
--   Phase 1: watch READS of the font glyph-data (we are then inside the 8-row blitter);
--            in the callback capture ip = arm9.r12 = the 4bpp-tile OUTPUT buffer pointer.
--            Accumulate [ipmin, ipmax] -> the tile buffer region.
--   Phase 2: watch READS of that tile buffer. The PCs reading it (excluding the known
--            blitter range) ARE the copy/scale consumer. Log them in analyze_log.py format.
-- Load ONCE after opening the ROM. Hands-free. Output: ctw_band_pc.log
-- Then resolve with:  py analyze_log.py ctw_band_pc.log

local LOGPATH = "E:\\claude session\\ctw_band_pc.log"
local RAM_LO, RAM_HI = 0x02000000, 0x023FFFFF
local HDR = 0x06FD0002          -- font header: type=2,nGlyphs=1789
local DATA_LEN = 0x5400         -- glyph-pixel region size
-- known blitter family range (these reads are EXPECTED; exclude from phase-2 PC log)
local BLIT_LO, BLIT_HI = 0x02000C00, 0x02001600

local function log(s)
  local f = io.open(LOGPATH, "a"); if f then f:write(s.."\n"); f:close() end; print(s)
end
do local f=io.open(LOGPATH,"w"); if f then f:write("=== ctw_band_trap ===\n"); f:close() end end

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
local function getip()
  local ok, v = pcall(memory.getregister, "arm9.r12")
  if ok and v then return v end
  return 0
end

-- ---- phase 1: learn the tile-buffer region from ip while inside the blitter ----
local ipmin, ipmax, ipsamples = nil, nil, 0
local function on_glyph_read(addr, size)
  local pc = getpc()
  if pc >= BLIT_LO and pc <= BLIT_HI then
    local ip = getip()
    if ip >= RAM_LO and ip <= RAM_HI then
      if not ipmin or ip < ipmin then ipmin = ip end
      if not ipmax or ip > ipmax then ipmax = ip end
      ipsamples = ipsamples + 1
    end
  end
end

-- ---- phase 2: log consumer PCs reading the tile buffer ----
local seen, samples, hits = {}, {}, 0
local function on_buf_read(addr, size)
  local pc = getpc()
  if pc >= BLIT_LO and pc <= BLIT_HI then return end  -- skip the blitter itself
  if not seen[pc] then seen[pc] = 0; samples[pc] = addr end
  seen[pc] = seen[pc] + 1; hits = hits + 1
end

local function dump_report()
  local arr = {}
  for pc, c in pairs(seen) do arr[#arr+1] = {pc=pc, c=c, a=samples[pc]} end
  table.sort(arr, function(x,y) return x.c > y.c end)
  local f = io.open(LOGPATH, "w"); if not f then return end
  f:write("=== ctw_band_trap report ===\n")
  f:write(string.format("tilebuf=[0x%08X..0x%08X] ipsamples=%d total reads=%d unique PCs=%d\n",
          ipmin or 0, ipmax or 0, ipsamples, hits, #arr))
  f:write("--- top reading PCs (copy/scale candidates) ---\n")
  for i = 1, math.min(#arr, 20) do
    local pc = arr[i].pc
    local b = {}
    for k = 0, 63 do b[#b+1] = string.format("%02x", memory.readbyte((pc-0x20)+k)) end
    f:write(string.format("PC=0x%08X  reads=%d  example_readaddr=0x%08X  bytes@0x%08X=%s\n",
            pc, arr[i].c, arr[i].a, pc-0x20, table.concat(b)))
  end
  f:close()
end

-- ---- main loop ----
local fb, glyph_at, buf_at, phase = nil, nil, nil, 1
local f, MAXF = 0, 16000

log("band-trap running: phase1 = learn tile buffer from ip...")
while f < MAXF do
  f = f + 1
  if (f % 12) == 0 then pcall(joypad.set, 1, {A=true}) end  -- mash A to reach intro dialogue
  emu.frameadvance()

  if not fb then
    if (f % 90) == 0 then
      fb = find_font_base()
      if fb then
        local ng = memory.readword(fb+2)
        glyph_at = fb + 4 + ng*4
        memory.registerread(glyph_at, DATA_LEN, on_glyph_read)
        log(string.format("font @0x%08X  phase1 watch glyph 0x%08X", fb, glyph_at))
      end
    end
  elseif phase == 1 then
    -- once we have a stable ip range from a real dialogue line, switch to phase 2
    if ipsamples > 800 and ipmin and ipmax and (ipmax - ipmin) < 0x4000 then
      memory.registerread(glyph_at, DATA_LEN, nil)
      buf_at = ipmin
      local buf_len = (ipmax - ipmin) + 0x40
      memory.registerread(buf_at, buf_len, on_buf_read)
      phase = 2
      log(string.format("phase2: tilebuf 0x%08X len 0x%X  (ipsamples=%d)", buf_at, buf_len, ipsamples))
    end
  else
    if (f % 120) == 0 then dump_report() end
    if hits > 6000 then log("enough hits, stopping"); break end
  end
  gui.text(2, 2, string.format("f=%d ph=%d font=%s ip=%d hits=%d",
           f, phase, fb and "Y" or "n", ipsamples, hits))
end

if glyph_at then pcall(memory.registerread, glyph_at, DATA_LEN, nil) end
if buf_at then pcall(memory.registerread, buf_at, (ipmax-ipmin)+0x40, nil) end
dump_report()
log(string.format("DONE f=%d phase=%d ipsamples=%d hits=%d (see %s)", f, phase, ipsamples, hits, LOGPATH))
if phase < 2 then
  log("Never reached phase2: ip range not learned. Let a dialogue line actually play,")
  log("or widen the (ipmax-ipmin) gate / raise the ipsamples threshold.")
elseif hits == 0 then
  log("Phase2 had no non-blitter reads of the tile buffer. The consumer may read a")
  log("DIFFERENT buffer (blitter may copy ip->band inline). Fall back to Method A (static).")
end
