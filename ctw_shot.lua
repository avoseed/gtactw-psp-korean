-- ctw_shot.lua : 현재 화면을 디스크에 저장(정확 픽셀 분석용). 대사 화면에서 실행.
-- 입력을 주지 않으므로 대사가 그대로 유지됨. 출력: E:\claude session\w8shot.png
for i = 1, 3 do emu.frameadvance() end
local ok = pcall(function() gui.savescreenshotas("E:\\claude session\\w8shot.png") end)
if not ok then pcall(function() gui.savescreenshot() end) end
print("saved w8shot.png (대사 화면이면 OK)")
-- 몇 장 더 (타자기 효과/타이밍 대비)
for n = 1, 5 do
  for i = 1, 20 do emu.frameadvance() end
  pcall(function() gui.savescreenshotas("E:\\claude session\\w8shot_" .. n .. ".png") end)
end
print("done: w8shot.png + w8shot_1..5.png")
