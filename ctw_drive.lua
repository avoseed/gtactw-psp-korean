-- ctw_drive.lua : drive past slot-select via scripted stylus, reach father dialogue.
local function frames(n) for i=1,n do emu.frameadvance() end end
local function tap(x,y,hold)
  for i=1,(hold or 6) do pcall(stylus.set,{x=x,y=y,touch=true}); emu.frameadvance() end
  pcall(stylus.set,{x=x,y=y,touch=false}); emu.frameadvance()
end
-- 1) clear any open dialog (autosave 注意) with A
for i=1,40 do if i%6==0 then pcall(joypad.set,1,{A=true}) end emu.frameadvance() end
-- 2) tap first save slot (DS lower-screen coords ~ x60,y70), twice in case of confirm
tap(60,70,8); frames(20); tap(60,70,8); frames(20)
tap(128,90,8); frames(20)                 -- also try center
-- 3) mash A through confirm + intro cutscene; auto-screenshot
local shots = 0
for f = 1, 4000 do
  if f % 12 == 0 then pcall(joypad.set, 1, {A=true}) end
  emu.frameadvance()
  if f % 90 == 0 then
    shots = shots + 1
    pcall(function() gui.savescreenshotas("E:\\claude session\\fd_"..string.format("%02d",shots)..".png") end)
    print("fd shot "..shots.." f="..f)
  end
  gui.text(2,2,"drive f="..f.." shots="..shots)
end
print("drive done")
