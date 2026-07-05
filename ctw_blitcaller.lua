-- 블리터 0x02000c80 호출자(오버레이) 로깅 → Ghidra 디컴파일 대상 특정
local BLIT = 0x02000C80
local log = {}
local seen = {}
local function onexec()
    -- ARM 링크레지스터 r14 = 호출자 복귀주소
    local lr = memory.getregister("arm9.r14")
    local sp = memory.getregister("arm9.r13")
    -- lr이 오버레이 영역(0x21fe2e0~0x2240000)이면 호출자
    if not seen[lr] then
        seen[lr] = true
        log[#log+1] = string.format("caller LR=%08X SP=%08X", lr, sp)
        -- 스택 상위 복귀주소도(간접 디스패치 대비)
        for i=0,6 do
            local v = memory.readdword(sp + i*4)
            if v >= 0x02000000 and v < 0x02400000 then
                log[#log+1] = string.format("   stack+%d=%08X", i*4, v)
            end
        end
    end
    if #log > 40 then
        local f = io.open("E:\claude session\blitcaller_log.txt","w")
        f:write(table.concat(log,"\n")); f:close()
        print("LOGGED "..#log.." lines -> blitcaller_log.txt")
        memory.registerexec(BLIT, nil)  -- 해제
    end
end
memory.registerexec(BLIT, onexec)
print("블리터 0x02000C80 호출자 로깅 시작. 대사 화면까지 진행하세요.")
