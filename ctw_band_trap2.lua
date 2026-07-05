-- ctw_band_trap2.lua : 진단 강화판. ph1이 왜 안 넘어가는지 로그에 전부 기록.
-- 변경점 vs v1:
--   * find_font_base는 동일(ctw_trap_auto에서 검증됨).
--   * ph1에서 읽기 콜백의 PC 분포 + r12(ip) 샘플값/min·max 를 로그에 주기 기록.
--   * 게이트 완화: reads>=250 이면 ip범위가 이상해도 ph2 진입(버퍼는 최빈 ip 주변 ±0x1000 창).
--   * r12가 무효(0/범위밖)면 그 사실을 명시 로깅 → 원인 즉시 판별.
-- Load ONCE after ROM open. 출력: ctw_band_pc.log

local LOGPATH = "E:\\claude session\\ctw_band_pc.log"
local RAM_LO, RAM_HI = 0x02000000, 0x023FFFFF
local HDR = 0x06FD0002
local DATA_LEN = 0x5400
local BLIT_LO, BLIT_HI = 0x02000C00, 0x02001600

local function log(s)
  local f = io.open(LOGPATH, "a"); if f then f:write(s.."\n"); f:close() end; print(s)
end
do local f=io.open(LOGPATH,"w"); if f then f:write("=== ctw_band_trap2 (diagnostic) ===\n"); f:close() end end

local function find_font_base()
  for a = RAM_LO, RAM_HI - 8, 4 do
    if memory.readdword(a) == HDR and memory.readbyte(a+4) <= 40 then return a end
  end
  return nil
end
local function reg(name)
  local ok, v = pcall(memory.getregister, name)
  if ok and v then return v end
  return nil
end
local function getpc()
  return reg("arm9.pc") or reg("arm9.r15") or 0
end

-- ph1 진단 누적
local rd_total = 0
local pc_hist = {}            -- pc -> count (읽기 콜백)
local ip_total, ip_inrange = 0, 0
local ipmin, ipmax = nil, nil
local ip_hist = {}            -- (ip & ~0xFFF) 버킷 -> count
local ip_samples_dbg = {}     -- 첫 12개 (pc, r12) 원시값
local r12_name = nil

local function pick_r12()
  -- 빌드별 레지스터 이름 차이 대비
  for _, n in ipairs({"arm9.r12","arm9.r12 ","arm9.ip","arm9.R12"}) do
    if reg(n) ~= nil then return n end
  end
  return "arm9.r12"
end

local function on_glyph_read(addr, size)
  rd_total = rd_total + 1
  local pc = getpc()
  pc_hist[pc] = (pc_hist[pc] or 0) + 1
  if pc >= BLIT_LO and pc <= BLIT_HI then
    local ip = reg(r12_name) or 0
    if #ip_samples_dbg < 12 then ip_samples_dbg[#ip_samples_dbg+1] = {pc=pc, ip=ip} end
    ip_total = ip_total + 1
    if ip >= RAM_LO and ip <= RAM_HI then
      ip_inrange = ip_inrange + 1
      if not ipmin or ip < ipmin then ipmin = ip end
      if not ipmax or ip > ipmax then ipmax = ip end
      local bucket = ip - (ip % 0x1000)
      ip_hist[bucket] = (ip_hist[bucket] or 0) + 1
    end
  end
end

-- ph2
local seen, samples, hits = {}, {}, 0
local function on_buf_read(addr, size)
  local pc = getpc()
  if pc >= BLIT_LO and pc <= BLIT_HI then return end
  if not seen[pc] then seen[pc] = 0; samples[pc] = addr end
  seen[pc] = seen[pc] + 1; hits = hits + 1
end

local function top_pcs(hist, n)
  local arr = {}
  for pc, c in pairs(hist) do arr[#arr+1] = {pc=pc, c=c} end
  table.sort(arr, function(x,y) return x.c > y.c end)
  local out = {}
  for i=1, math.min(#arr, n) do out[#out+1] = string.format("0x%08X:%d", arr[i].pc, arr[i].c) end
  return table.concat(out, "  ")
end

local function diag(tag)
  log(string.format("[%s] reads=%d  blitPCreads(ip_total)=%d  ip_inRange=%d  ip=[0x%08X..0x%08X]",
    tag, rd_total, ip_total, ip_inrange, ipmin or 0, ipmax or 0))
  log("   top read PCs: " .. top_pcs(pc_hist, 6))
  log("   top ip buckets: " .. top_pcs(ip_hist, 5))
  if #ip_samples_dbg > 0 then
    local s = {}
    for _, e in ipairs(ip_samples_dbg) do s[#s+1] = string.format("pc%08X/r12=%08X", e.pc, e.ip) end
    log("   r12 raw samples ("..r12_name.."): " .. table.concat(s, " "))
  end
end

local function dump_ph2()
  local arr = {}
  for pc, c in pairs(seen) do arr[#arr+1] = {pc=pc, c=c, a=samples[pc]} end
  table.sort(arr, function(x,y) return x.c > y.c end)
  log(string.format("--- PH2 consumer PCs (copy/scale candidates) total=%d unique=%d ---", hits, #arr))
  for i = 1, math.min(#arr, 20) do
    local pc = arr[i].pc
    local b = {}
    for k = 0, 63 do b[#b+1] = string.format("%02x", memory.readbyte((pc-0x20)+k)) end
    log(string.format("PC=0x%08X  reads=%d  example_readaddr=0x%08X  bytes@0x%08X=%s",
      pc, arr[i].c, arr[i].a, pc-0x20, table.concat(b)))
  end
end

-- ---- main ----
local fb, glyph_at, phase, buf_at, buf_len = nil, nil, 1, nil, nil
local f, MAXF = 0, 18000
r12_name = pick_r12()
log("band-trap2 running. r12 reg name = " .. r12_name)

while f < MAXF do
  f = f + 1
  if (f % 12) == 0 then pcall(joypad.set, 1, {A=true}) end
  emu.frameadvance()

  if not fb then
    if (f % 90) == 0 then
      fb = find_font_base()
      if fb then
        local ng = memory.readword(fb+2)
        glyph_at = fb + 4 + ng*4
        memory.registerread(glyph_at, DATA_LEN, on_glyph_read)
        log(string.format("font @0x%08X  ng=%d  watch glyph 0x%08X len 0x%X", fb, ng, glyph_at, DATA_LEN))
      end
    end
  elseif phase == 1 then
    if (f % 180) == 0 then diag("ph1") end       -- 매 3초 진단 기록
    -- 완화 게이트: 충분히 읽혔고 in-range ip가 있으면 진입
    if rd_total >= 250 and ip_inrange >= 50 and ipmin and ipmax then
      -- 버퍼: 범위가 합리적이면 그대로, 너무 넓으면 최빈 버킷 ±0x1000
      if (ipmax - ipmin) <= 0x4000 then
        buf_at = ipmin; buf_len = (ipmax - ipmin) + 0x40
      else
        local best, bc = ipmin, -1
        for b, c in pairs(ip_hist) do if c > bc then bc = c; best = b end end
        buf_at = best - 0x1000; buf_len = 0x3000
      end
      memory.registerread(glyph_at, DATA_LEN, nil)
      memory.registerread(buf_at, buf_len, on_buf_read)
      phase = 2
      log(string.format("PH2 ENTER: tilebuf 0x%08X len 0x%X  (reads=%d ip_inrange=%d range=0x%X)",
        buf_at, buf_len, rd_total, ip_inrange, (ipmax-ipmin)))
      diag("ph1-final")
    end
  else
    if (f % 180) == 0 then
      log(string.format("[ph2] buf hits=%d", hits))
      if hits > 0 then dump_ph2() end
    end
    if hits > 4000 then log("enough ph2 hits"); break end
  end
  gui.text(2, 2, string.format("f=%d ph=%d font=%s rd=%d ipIR=%d hits=%d",
    f, phase, fb and "Y" or "n", rd_total, ip_inrange, hits))
end

if glyph_at then pcall(memory.registerread, glyph_at, DATA_LEN, nil) end
if buf_at then pcall(memory.registerread, buf_at, buf_len, nil) end
diag("final")
if phase >= 2 then dump_ph2() end
log(string.format("DONE f=%d phase=%d reads=%d ip_inrange=%d hits=%d", f, phase, rd_total, ip_inrange, hits))
if not fb then
  log("진단: 폰트 못 찾음(fb=nil). HDR/스캔 문제 → 보고 요망.")
elseif rd_total == 0 then
  log("진단: 글리프 읽기 0 → 대사가 렌더 안 됐거나 watch 영역이 틀림.")
elseif ip_total == 0 then
  log("진단: 읽기는 있으나 BLIT PC(0xC00~0x1600) 밖 → 블리터 PC 가정 틀림. top read PCs 확인.")
elseif ip_inrange == 0 then
  log("진단: r12가 RAM범위 밖/무효 → r12 이름/의미 문제. r12 raw samples 확인.")
elseif phase < 2 then
  log("진단: 임계 미달(reads/ip_inrange 부족). 대사 한 줄 더 띄우며 재실행.")
elseif hits == 0 then
  log("진단: PH2에서 타일버퍼 읽는 비-블리터 PC 0 → 블리터가 밴드로 인라인 복사. 쓰기-감시판 필요.")
end
