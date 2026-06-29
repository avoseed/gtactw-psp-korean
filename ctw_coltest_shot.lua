-- ctw_coltest_shot.lua : mash through intro, auto-save periodic screenshots.
local dir = "E:\\claude session\\"
local f, shots = 0, 0
local function shot()
  shots = shots + 1
  local name = dir .. "shot_" .. string.format("%02d", shots) .. ".png"
  local ok = pcall(function() gui.savescreenshotas(name) end)
  if not ok then pcall(function() gui.savescreenshot() end) end
  print("shot " .. shots .. " f=" .. f)
end
while shots < 40 do
  f = f + 1
  if f % 15 == 0 then pcall(joypad.set, 1, {A=true}) end
  emu.frameadvance()
  if f % 80 == 0 then shot() end
  gui.text(2, 2, "coltest f=" .. f .. " shots=" .. shots)
end
print("done: " .. shots .. " shots saved")
