--[[
Pure Lua socket compatibility module
Provides socket.gettime() and socket.sleep() without requiring socket.core
This allows the standalone binary to work without C extensions
]]

local socket_compat = {}

-- High-resolution time function
-- Uses a combination of os.time() and os.clock() for sub-second precision
local start_wall_time = os.time()
local start_cpu_time = os.clock()

function socket_compat.gettime()
    -- Get current wall time (seconds since epoch)
    local current_wall_time = os.time()
    
    -- Get elapsed CPU time since start (more precise for short durations)
    local elapsed_cpu = os.clock() - start_cpu_time
    
    -- Combine: use wall time as base, add fractional seconds from CPU clock
    -- This gives us sub-second precision without requiring C extensions
    -- Note: os.clock() is CPU time, not wall clock, but for timer purposes
    -- the relative precision is what matters
    return current_wall_time + (elapsed_cpu % 1.0)
end

-- Sleep function using busy-wait (since we don't have socket.core)
-- For short sleeps (< 1 second), this is acceptable
function socket_compat.sleep(seconds)
    if seconds <= 0 then
        return
    end
    
    -- Simple busy-wait using os.clock()
    -- For very short sleeps (< 0.1s), this is fine
    -- For longer sleeps, we could use os.execute("sleep") but that's not portable
    local start = os.clock()
    while (os.clock() - start) < seconds do
        -- Small delay to prevent 100% CPU usage
        -- This is a simple busy-wait, but acceptable for short durations
    end
end

-- Try to load socket.core if available (for TCP connections)
-- Supports both static linking (luaopen_socket_core in binary) and dynamic loading (.so file)
local socket_core = nil
local socket_core_loaded = false

-- Try to load socket.core from various possible locations
local function try_load_socket_core()
    if socket_core_loaded then
        return socket_core
    end
    
    -- First, try if socket.core is statically linked (available as a function)
    -- This happens when the binary is linked with libsocket_core.a
    local ok, loader = pcall(function()
        -- Try to get the luaopen_socket_core function directly
        -- If statically linked, it should be available in package.loaded
        return package.loaded["socket.core"]
    end)
    
    if ok and loader then
        socket_core = loader
        socket_core_loaded = true
        return socket_core
    end
    
    -- Try require first (if luasocket is installed)
    local ok, core = pcall(function() return require("socket.core") end)
    if ok and core then
        socket_core = core
        socket_core_loaded = true
        return socket_core
    end
    
    -- Try package.loadlib for dynamic loading (common locations)
    -- First try relative to the binary (for standalone mode)
    local possible_paths = {
        "./socket/core.so",  -- Relative to binary (for standalone)
        "socket/core.so",    -- Alternative relative path
        "/usr/lib/x86_64-linux-gnu/lua/5.3/socket/core.so",
        "/usr/lib/lua/5.3/socket/core.so",
        "/usr/local/lib/lua/5.3/socket/core.so",
    }
    
    for _, path in ipairs(possible_paths) do
        local ok, loader = pcall(function() return package.loadlib(path, "luaopen_socket_core") end)
        if ok and loader then
            local success, core = pcall(loader)
            if success and core then
                socket_core = core
                socket_core_loaded = true
                return socket_core
            end
        end
    end
    
    socket_core_loaded = true  -- Mark as tried
    return nil
end

-- Provide a socket table that matches luasocket's API
local socket = {
    gettime = socket_compat.gettime,
    sleep = socket_compat.sleep,
}

-- Try to load socket.core and add its functions
local core = try_load_socket_core()
if core then
    -- Merge socket.core functions into our socket table
    for k, v in pairs(core) do
        socket[k] = v
    end
    -- Also provide socket.connect and socket.tcp if available
    if core.connect then
        socket.connect = core.connect
    end
    if core.tcp then
        socket.tcp = core.tcp
    end
else
    -- Provide error functions that explain the limitation
    socket.connect = function(host, port)
        error(string.format(
            "socket.connect requires socket.core (C extension). " ..
            "For standalone binary, please ensure luasocket is installed: " ..
            "luarocks install luasocket"
        ))
    end
    socket.tcp = function()
        error("socket.tcp requires socket.core (C extension). " ..
              "For standalone binary, please ensure luasocket is installed: " ..
              "luarocks install luasocket")
    end
end

return socket

