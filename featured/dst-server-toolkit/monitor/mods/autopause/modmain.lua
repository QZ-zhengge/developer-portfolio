-- 无人自动暂停 / 有人恢复，向日志打印 [AUTOPAUSE] 标记供监控读取。
--
-- 专用服务器 Lua 沙箱实测坑（DST build 740477）：
--   * ms_playerjoined / ms_playerleft 在 TheWorld 上 Push（player_common.lua 853/1195 行），
--     断线时 ms_playerleft 一定触发、玩家实体仍在、AllPlayers 同步移除 -> 无残留，最可靠。
--   * TheNet:GetClientTable() 是 C++ 原生实现，客户端断开后那一行【会残留】，
--     用它做判定会导致"退出后仍认为有人"-> 永远不暂停。绝不能用于 pause/unpause 判定。
--   * 暂停接口 TheNet:SetServerPaused(true/false)。沙箱无 pcall，用 print 自查。

local g_players = {}        -- userid -> true，唯一真相源
local g_last_state = nil

local function CountSet(t)
    local c = 0
    for _ in pairs(t) do c = c + 1 end
    return c
end

local function SafeUserid(p)
    if p == nil then return nil end
    local uid = p.userid
    if type(uid) ~= "string" or uid == "" then return nil end
    return uid
end

local function SyncPause(force_log)
    local tn = GLOBAL.TheNet
    if tn == nil or tn.SetServerPaused == nil then return end
    local n = 0
    for _ in pairs(g_players) do n = n + 1 end
    if n == 0 then
        tn:SetServerPaused(true)
    else
        tn:SetServerPaused(false)
    end
    if force_log or g_last_state ~= (n == 0 and "paused" or "running") then
        print(string.format("[AUTOPAUSE] state=%s players=%d",
            n == 0 and "paused" or "running", n))
        g_last_state = n == 0 and "paused" or "running"
    end
end

-- 用 AllPlayers 重算集合（master sim 在玩家 remove 时同步维护，无残留）
local function RebuildFromAllPlayers()
    local live = {}
    local n = 0
    for _, p in pairs(GLOBAL.AllPlayers) do
        local u = SafeUserid(p)
        if u then live[u] = true; n = n + 1 end
    end
    g_players = live
    return n
end

AddPrefabPostInit("world", function(world)
    -- world 是有效的 TheWorld 实例（AddGamePostInit 不传参，故用 PrefabPostInit）
    if world == nil then return end
    -- 加入：spawn 进世界后触发
    world:ListenForEvent("ms_playerjoined", function(w, player)
        local u = SafeUserid(player)
        if u then g_players[u] = true end
        print("[AUTOPAUSE-DBG] JOIN userid=" .. tostring(u))
        SyncPause(true)
    end)
    -- 离开：断线/remove 时触发，参数为仍在的玩家实体
    world:ListenForEvent("ms_playerleft", function(w, player)
        local u = SafeUserid(player)
        if u then g_players[u] = nil end
        -- 用 AllPlayers 兜底重算，避免个别事件漏触发导致计数漂移
        RebuildFromAllPlayers()
        print("[AUTOPAUSE-DBG] LEFT userid=" .. tostring(u)
            .. " -> now=" .. tostring(CountSet(g_players)))
        SyncPause(true)
    end)

    -- 兜底：每 5 秒用 AllPlayers 校正（事件万一漏触发也能自愈）
    world:DoPeriodicTask(5, function()
        local n = RebuildFromAllPlayers()
        print("[AUTOPAUSE-DBG] tick AllPlayers=" .. tostring(n)
            .. " set=" .. tostring(CountSet(g_players)))
        SyncPause(false)
    end)

    -- 启动即暂停（空服）
    SyncPause(true)
end)

-- 控制台兜底：管理员按 ~ 输入 c_unstickpause() 强制同步一次
GLOBAL.c_unstickpause = function()
    RebuildFromAllPlayers()
    SyncPause(true)
end
