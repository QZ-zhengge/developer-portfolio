-- manualpause: 通过 /tmp/dst_pause_state 文件控制服务器时间
-- 文件内容 1=暂停  0=运行；文件不存在=运行
-- 监控页面 /api/pause /api/resume /api/toggle 写入此文件（鉴权：PAUSE_TOKEN=qige_060803）

local PAUSE_FILE = "/tmp/dst_pause_state"
local POLL = 2  -- 秒

local g_last_state = nil

local function read_state()
    local f = io.open(PAUSE_FILE, "r")
    if f == nil then return 0 end
    local s = f:read("*l")
    f:close()
    s = (s and s:match("^%s*(.-)%s*$")) or ""
    if s == "1" then return 1 end
    return 0
end

local function SyncPause(force)
    local TheNet = GLOBAL.TheNet
    if TheNet == nil or TheNet.SetServerPaused == nil then return end
    local want_paused = (read_state() == 1)
    if want_paused then
        TheNet:SetServerPaused(true)
    else
        TheNet:SetServerPaused(false)
    end
    if force or g_last_state == nil or g_last_state ~= want_paused then
        print(string.format("[MANUALPAUSE] state=%s source=%s",
            want_paused and "paused" or "running",
            want_paused and "file=1" or "file=0"))
        g_last_state = want_paused
    end
end

-- 控制台兜底命令（管理员在游戏里按 ~ 输入 manualpause_pause() / manualpause_resume() / manualpause_toggle()）
GLOBAL.manualpause_pause = function()
    local f = io.open(PAUSE_FILE, "w"); if f then f:write("1"); f:close() end
    SyncPause(true)
end
GLOBAL.manualpause_resume = function()
    local f = io.open(PAUSE_FILE, "w"); if f then f:write("0"); f:close() end
    SyncPause(true)
end
GLOBAL.manualpause_toggle = function()
    local cur = read_state()
    local nxt = (cur == 1) and 0 or 1
    local f = io.open(PAUSE_FILE, "w"); if f then f:write(tostring(nxt)); f:close() end
    SyncPause(true)
end

AddPrefabPostInit("world", function(inst)
    if inst.manualpause_started then return end
    inst.manualpause_started = true
    -- 启动后立即同步（根据文件决定暂停/运行）
    inst:DoTaskInTime(1, function() SyncPause(true) end)
    -- 每 2 秒读一次文件
    inst:DoPeriodicTask(POLL, function() SyncPause(false) end)
end)
