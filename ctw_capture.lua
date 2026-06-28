-- ctw_capture.lua : unman the ROW/RULER probe capture loop in DeSmuME.
-- Two modes:
--   (1) AUTO-SHOT: watch the dialogue band (bottom of lower screen). Whenever ink
--       appears/changes there and is stable, auto-save a screenshot. So you just play
--       to the dialogue once per probe ROM and the PNG is captured hands-free.
--   (2) MACRO: optional scripted button presses to blow through the intro to the first
--       dialogue without manual input (tune PRESS_SCHEDULE to your build's timing).
--
-- Screenshots go to DeSmuME's screenshot dir; we also log frame+name to ctw_capture.log.
-- The dialogue band in the *combined* 256x384 grab is y=354..361 (see probes.py).

local LOGPATH = "E:\\claude session\\ctw_capture.log"
local function log(s) local f=io.open(LOGPATH,"a"); if f then f:write(s.."\n"); f:close() end; print(s) end

-- ---- optional intro macro: {frame_to_press = "button"} ----
-- Leave empty to drive manually. Buttons: A,B,X,Y,start,select,up,down,left,right.
local PRESS_SCHEDULE = {
  -- example (tune): hold A every ~30f for the first 600 frames to skip logos/menus
}
local USE_MACRO = false

-- ---- auto-shot config ----
-- Lower-screen-only native res is 256x192; the lower screen's dialogue strip is the
-- bottom ~8 rows: y in [184,191] on the sub screen. We sample sub-screen pixels.
local BAND_Y0, BAND_Y1 = 184, 191
local SAMPLE_XS = {40,60,80,100,120,140,160,180,200}
local last_sig, stable, shot_count = nil, 0, 0

local function band_signature()
  -- read sub-screen pixels via gui.getpixel if available; else fall back to memory.
  local sum = 0
  for _, x in ipairs(SAMPLE_XS) do
    for y = BAND_Y0, BAND_Y1 do
      local ok, r,g,b = pcall(gui.getpixel, x, y)   -- DeSmuME: lower screen coords
      if ok and r then sum = sum + r + g + b end
    end
  end
  return math.floor(sum / 16)
end

local function take_shot(tag)
  shot_count = shot_count + 1
  local name = string.format("E:\\claude session\\autoshot_%s_%d.png", tag, shot_count)
  local done = false
  for _, fn in ipairs({"savescreenshotas","savescreenshot"}) do
    if gui[fn] then local ok = pcall(gui[fn], name); if ok then done=true; break end end
  end
  if not done then pcall(function() gui.savescreenshot() end) end
  log(string.format("SHOT #%d tag=%s frame=%d -> %s", shot_count, tag, emu.framecount and emu.framecount() or -1, name))
end

log("=== ctw_capture start (auto-shot on stable dialogue ink) ===")
local f = 0
while true do
  f = f + 1
  if USE_MACRO and PRESS_SCHEDULE[f] then
    local t = {}; t[PRESS_SCHEDULE[f]] = true; joypad.set(1, t)
  end
  emu.frameadvance()
  local sig = band_signature()
  if sig and sig > 12 then            -- there is ink in the band
    if last_sig and math.abs(sig - last_sig) < 2 then
      stable = stable + 1
      if stable == 8 then take_shot("dlg") end   -- stable for 8 frames -> capture once
    else
      stable = 0
    end
    last_sig = sig
  else
    last_sig = nil; stable = 0
  end
  gui.text(4, 4, string.format("cap f=%d sig=%s shots=%d", f, tostring(sig), shot_count))
end
