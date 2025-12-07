#!/usr/bin/env lua
-- Test script to verify all dependencies are installed correctly

print("Testing Lua dependencies...")
print("")

-- Test dkjson
local success, json = pcall(function() return require("dkjson") end)
if success then
    print("✓ dkjson loaded successfully")
    local test_data = {test = "value", number = 123}
    local encoded = json.encode(test_data)
    print("  JSON encoding test: " .. encoded)
else
    print("✗ dkjson failed to load: " .. tostring(json))
end

print("")

-- Test socket
local success, socket = pcall(function() return require("socket") end)
if success then
    print("✓ luasocket loaded successfully")
    print("  Current time: " .. tostring(socket.gettime()))
else
    print("✗ luasocket failed to load: " .. tostring(socket))
end

print("")

-- Test mqtt
local success, mqtt = pcall(function() return require("mqtt") end)
if success then
    print("✓ mqtt loaded successfully")
    print("  MQTT version: " .. (mqtt._VERSION or "unknown"))
    print("  Type: " .. type(mqtt))
else
    print("✗ mqtt failed to load: " .. tostring(mqtt))
end

print("")
print("Dependency test complete!")

