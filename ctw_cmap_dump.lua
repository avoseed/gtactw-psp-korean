-- ctw_cmap_dump.lua : dump the full runtime cmap table[0..0x3FFF] from RAM.
local OUT = "E:\\claude session\\cmap_full.bin"
local base = memory.readdword(0x02000C60)
print(string.format("cmap base = 0x%08X", base))
local f = io.open(OUT, "wb")
local nz = 0
for code = 0, 0x3FFF do
  local rec = memory.readdword(base + code*4)
  if rec ~= 0 then nz = nz + 1 end
  f:write(string.char(rec % 256,
                      math.floor(rec/256) % 256,
                      math.floor(rec/65536) % 256,
                      math.floor(rec/16777216) % 256))
end
f:close()
print(string.format("dumped 0x4000 entries (%d non-zero) -> %s", nz, OUT))
