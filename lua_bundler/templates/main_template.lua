#!/usr/bin/env lua
--[[
Example main.lua template for Lua Bundler

This template shows how to:
1. Setup module aliases for bundled dependencies
2. Load C extensions (if needed)
3. Use modules normally after setup
]]

-- Load module resolution helper
-- Note: In bundled binary, this will be embedded
-- You may need to adjust the path based on your project structure
local setup_modules = require("lua_bundler.templates.setup_modules")

-- Setup module aliases BEFORE any require() calls
-- Map short names to embedded names (used by luastatic)
setup_modules.setup_aliases({
    ["mqtt"] = "deps.mqtt.init",      -- If using mqtt library
    ["dkjson"] = "deps.dkjson",       -- If using dkjson
    -- Add more aliases as needed
})

-- Setup C extensions (if using static linking)
-- This is optional - only needed if you have C extensions
local socket_core = setup_modules.try_load_c_extension(
    "socket.core",
    "luaopen_socket_core",
    {
        "./socket/core.so",  -- Relative to binary
        "socket/core.so",
        "/usr/lib/lua/5.3/socket/core.so",
    }
)

if socket_core then
    -- Merge socket.core functions into socket table
    local socket = require("socket") or {}
    for k, v in pairs(socket_core) do
        socket[k] = v
    end
    package.loaded["socket"] = socket
end

-- Now you can use require() normally
local json = require("dkjson")  -- Will use alias
local mqtt = require("mqtt")     -- Will use alias

-- Your application code here
print("Application started!")
print("Module aliases configured:", #setup_modules.list_aliases())

-- Example: Use a module
local data = { name = "test", value = 123 }
local json_str = json.encode(data)
print("JSON:", json_str)

