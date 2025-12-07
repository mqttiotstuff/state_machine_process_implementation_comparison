#!/usr/bin/env lua
--[[
State Machine Runner: bedroom_presence_monitor
Lua implementation

This script connects to MQTT, listens to topics from home/esp04,
and publishes state changes to analysis/bedroom_presence_monitor.
]]

-- CRITICAL: Immediate debug output - must be first executable line
io.stderr:write("=== SCRIPT STARTED ===\n")
io.stderr:flush()
io.write("=== SCRIPT STARTED (stdout) ===\n")
io.flush()

-- Debug logging function
local function debug_log(msg)
    io.stderr:write(string.format("[DEBUG] %s\n", tostring(msg)))
    io.stderr:flush()
    io.write(string.format("[DEBUG] %s\n", tostring(msg)))
    io.flush()
end

debug_log("Debug logging function defined")

-- Error handler to catch and print errors
local function error_handler(err)
    io.stderr:write("ERROR: " .. tostring(err) .. "\n")
    io.stderr:write(debug.traceback() .. "\n")
    io.stderr:flush()
    os.exit(1)
end

-- Wrap main code in xpcall to catch errors
local function main()
    debug_log("=== Starting main.lua ===")
    debug_log("Lua version: " .. _VERSION)
    debug_log("arg count: " .. tostring(#arg))
    
    -- Set up aliases for luastatic-embedded modules
    -- luastatic embeds modules with keys like "deps.mqtt.init" but require("mqtt") looks for "mqtt"
    -- We need to create aliases in package.preload so require() can find them
    local function setup_module_aliases()
        debug_log("Setting up module aliases...")
        
        -- Create aliases in package.preload that load from the luastatic bundle
        -- The loader program sets up lua_bundle, but we can't access it directly
        -- Instead, we'll use package.preload to intercept require() calls
        
        -- For mqtt: require("mqtt") should load "deps.mqtt.init"
        package.preload["mqtt"] = function()
            debug_log("  Loading mqtt via alias...")
            local mqtt_module = require("deps.mqtt.init")
            debug_log("  ✓ mqtt loaded via alias")
            return mqtt_module
        end
        
        -- For mqtt submodules: mqtt.client, mqtt.ioloop, etc.
        -- These are loaded as "deps.mqtt.client", "deps.mqtt.ioloop", etc.
        local mqtt_submodules = {"client", "ioloop", "protocol", "protocol4", "protocol5", "luasocket", "luasocket-copas", "luasocket_ssl", "ngxsocket", "bit53", "bitwrap", "tools"}
        for _, submod in ipairs(mqtt_submodules) do
            package.preload["mqtt." .. submod] = function()
                debug_log("  Loading mqtt." .. submod .. " via alias...")
                local mod = require("deps.mqtt." .. submod)
                debug_log("  ✓ mqtt." .. submod .. " loaded via alias")
                return mod
            end
        end
        
        -- For dkjson: require("dkjson") should load "deps.dkjson"
        package.preload["dkjson"] = function()
            debug_log("  Loading dkjson via alias...")
            local dkjson_module = require("deps.dkjson")
            debug_log("  ✓ dkjson loaded via alias")
            return dkjson_module
        end
        
        -- For socket: use our pure Lua compatibility module instead of luasocket
        -- luasocket requires socket.core (C extension) which can't be embedded
        package.preload["socket"] = function()
            debug_log("  Loading socket compatibility module...")
            local socket_module = require("lib_state_machine.socket_compat")
            debug_log("  ✓ socket compatibility module loaded")
            return socket_module
        end
        
        debug_log("Module aliases created in package.preload")
    end
    
    -- Set up aliases before requiring modules
    debug_log("Calling setup_module_aliases()...")
    setup_module_aliases()
    debug_log("Module aliases setup complete")
    
    debug_log("Requiring mqtt...")
    local mqtt = require("mqtt")
    debug_log("✓ mqtt loaded successfully")
    
    debug_log("Requiring dkjson...")
    local json = require("dkjson")
    debug_log("✓ dkjson loaded successfully")
    
    debug_log("Requiring socket...")
    local socket = require("socket")
    debug_log("✓ socket loaded successfully")
    
    debug_log("Requiring lib_state_machine.state_machine_engine...")
    local StateMachineEngine = require("lib_state_machine.state_machine_engine")
    debug_log("✓ StateMachineEngine loaded successfully")
    
    debug_log("Requiring home_esp04.ingester...")
    local HomeEsp04PayloadIngester = require("home_esp04.ingester")
    debug_log("✓ HomeEsp04PayloadIngester loaded successfully")
    
    debug_log("Requiring bedroom_presence_monitor...")
    local bedroom_sm = require("bedroom_presence_monitor")
    debug_log("✓ bedroom_presence_monitor loaded successfully")

    debug_log("Parsing command line arguments...")
    -- Parse command line arguments (excluding password for security)
    local args = {}
    for i = 1, #arg do
        if arg[i] == "--broker" then
            args.broker = arg[i + 1] or "192.168.4.16"
        elseif arg[i] == "--port" then
            args.port = tonumber(arg[i + 1]) or 1883
        elseif arg[i] == "--username" then
            args.username = arg[i + 1]
        elseif arg[i] == "--password" then
            io.stderr:write("⚠️  WARNING: --password flag is deprecated for security reasons.\n")
            io.stderr:write("   Use MQTT_PASSWORD environment variable or --password-file instead.\n")
            io.stderr:flush()
            args.password = arg[i + 1]  -- Still allow for backward compatibility, but warn
        elseif arg[i] == "--password-file" then
            local password_file = arg[i + 1]
            if password_file then
                local file = io.open(password_file, "r")
                if file then
                    args.password = file:read("*line")  -- Read first line, trim whitespace
                    file:close()
                    if args.password then
                        args.password = args.password:match("^%s*(.-)%s*$")  -- Trim whitespace
                    end
                    debug_log("  Password loaded from file: " .. password_file)
                else
                    io.stderr:write("❌ Error: Cannot read password file: " .. password_file .. "\n")
                    os.exit(1)
                end
            end
        end
    end
    debug_log("  broker: " .. tostring(args.broker))
    debug_log("  port: " .. tostring(args.port))
    debug_log("  username: " .. tostring(args.username or "none"))
    
    -- Set defaults
    args.broker = args.broker or "192.168.4.16"
    args.port = args.port or 1883
    args.username = args.username or "sys"
    
    -- SECURITY: Load password from environment variable first (most secure)
    -- Then try password file, then command line (with warning), then default
    if not args.password then
        args.password = os.getenv("MQTT_PASSWORD")
        if args.password then
            debug_log("  Password loaded from MQTT_PASSWORD environment variable")
        end
    end
    
    -- If still no password, try default password file location
    if not args.password then
        local default_password_file = os.getenv("MQTT_PASSWORD_FILE") or ".mqtt_password"
        local file = io.open(default_password_file, "r")
        if file then
            args.password = file:read("*line")
            file:close()
            if args.password then
                args.password = args.password:match("^%s*(.-)%s*$")  -- Trim whitespace
                debug_log("  Password loaded from default file: " .. default_password_file)
            end
        end
    end
    
    -- Final fallback (with warning)
    if not args.password then
        io.stderr:write("⚠️  WARNING: No password provided. Using default (insecure).\n")
        io.stderr:write("   Set MQTT_PASSWORD environment variable or use --password-file for security.\n")
        io.stderr:flush()
        args.password = "xxxxxxx"  -- Default fallback
    end
    
    debug_log("Building state machine...")
    -- Build state machine
    local state_machine = bedroom_sm.build_state_machine()
    debug_log("✓ State machine built: " .. state_machine.name)
    debug_log("  Initial state: " .. tostring(state_machine:get_current_state() or "None"))
    
    debug_log("Creating ingester...")
    -- Create ingester
    local ingester = HomeEsp04PayloadIngester:new(nil, "home/esp04")
    debug_log("✓ Ingester created")

-- Create engines and state topic first (needed by callbacks)
local engines = {}
local state_topic = "analysis/bedroom_presence_monitor"

-- MQTT client will be created later, we'll store a reference
local mqtt_client = nil

-- Create timeout callbacks (capture variables in closure)
local function create_timeout_callback(topic)
    return function(transition_info)
        local engine = engines[topic]
        if not engine then
            print(string.format("⚠ Warning: No engine found for topic %s", topic))
            return
        end
        if not mqtt_client then
            print("⚠ Warning: MQTT client not available yet")
            return
        end
        local state_info = {
            state_machine = "bedroom_presence_monitor",
            current_state = engine:get_current_state(),
            timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ"),
            change = transition_info,
            topic = "timeout/inactivity",
            inactivity_info = nil
        }
        local state_payload = json.encode(state_info, {indent = true})
        mqtt_client:publish({topic = state_topic, payload = state_payload, qos = 1})
        print("⏰ Inactivity timeout reached (30 seconds without movement)")
        print(string.format("📤 Published state change to %s: %s -> %s", 
            state_topic, 
            transition_info.old_state or "?", 
            transition_info.new_state or "?"))
    end
end

local function create_empty_delay_callback(topic)
    return function(transition_info)
        local engine = engines[topic]
        if not engine then
            print(string.format("⚠ Warning: No engine found for topic %s", topic))
            return
        end
        if not mqtt_client then
            print("⚠ Warning: MQTT client not available yet")
            return
        end
        local state_info = {
            state_machine = "bedroom_presence_monitor",
            current_state = engine:get_current_state(),
            timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ"),
            change = transition_info,
            topic = "delay/empty",
            inactivity_info = nil
        }
        local state_payload = json.encode(state_info, {indent = true})
        mqtt_client:publish({topic = state_topic, payload = state_payload, qos = 1})
        print("⏳ Empty transition after delay (30s without movement)")
        print(string.format("📤 Published state change to %s: %s -> %s", 
            state_topic, 
            transition_info.old_state or "?", 
            transition_info.new_state or "?"))
    end
end

local timeout_callback = create_timeout_callback("home/esp04")
local empty_delay_callback = create_empty_delay_callback("home/esp04")

engines["home/esp04"] = StateMachineEngine:new(
    state_machine,
    ingester,
    30,  -- inactivity_timeout_seconds
    30,  -- empty_delay_seconds
    timeout_callback,
    empty_delay_callback
)
print(string.format("✓ State machine engine created for home/esp04"))
print(string.format("  Current state: %s", engines["home/esp04"]:get_current_state() or "None"))

-- MQTT client
local client_config = {
    uri = args.broker .. ":" .. args.port,  -- luamqtt expects "host:port" format, not "mqtt://host:port"
    id = "statemachine_bedroom_presence_monitor",
    clean = true,
    username = args.username,
    password = args.password
}
-- SECURITY: Don't print password in logs
print(string.format("MQTT config: broker=%s:%d, username=%s, password=%s", 
    args.broker, args.port, args.username or "none", 
    args.password and "***" or "none"))
mqtt_client = mqtt.client(client_config)  -- Assign to the variable in outer scope

-- MQTT callbacks
mqtt_client:on("connect", function(client)
    print(string.format("✓ Connected to MQTT broker %s:%d", args.broker, args.port))
    print(string.format("  Current state: %s", engines["home/esp04"]:get_current_state()))
    
    -- Subscribe to topics (use mqtt_client, not the callback parameter)
    local topics = {"home/esp04/sensors/health", "home/esp04/sensors/body"}
    for _, topic in ipairs(topics) do
        local ok, err = mqtt_client:subscribe({topic = topic, qos = 1})
        if ok then
            print(string.format("  Subscribed to: %s", topic))
        else
            print(string.format("  ❌ Failed to subscribe to %s: %s", topic, tostring(err)))
        end
    end
end)

mqtt_client:on("close", function(client)
    print("Disconnected from MQTT broker")
end)

mqtt_client:on("error", function(err, client)
    print(string.format("❌ MQTT error: %s", tostring(err)))
    if client and client.connection then
        print("  Connection exists")
    else
        print("  No active connection")
    end
end)

mqtt_client:on("message", function(packet, client)
    -- luamqtt calls handle("message", packet, self), so callback receives (packet, client)
    local topic = packet and packet.topic or nil
    local payload = (packet and packet.payload) or ""
    local timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ")
    
    if not topic then
        print(string.format("⚠ Warning: Received message without topic"))
        return
    end
    
    print(string.format("📥 Received message on %s: %s", topic, payload))
    
    -- Find which main topic this belongs to
    local main_topic = nil
    if topic and string.find(topic, "home/esp04") then
        main_topic = "home/esp04"
    end
    
    if not main_topic then
        print(string.format("⚠ Warning: Topic %s does not match any main topic", topic))
        return
    end
    
    -- Process message through state machine engine
    local success, result = pcall(function()
        local engine = engines[main_topic]
        local old_state = engine:get_current_state()
        local result = engine:process_message(topic, payload, timestamp)
        local new_state = engine:get_current_state()
        
        print(string.format("  Processed: type=%s, processed=%s", 
            result.type or "?", 
            tostring(result.processed)))
        print(string.format("  State: %s -> %s", old_state or "?", new_state or "?"))
        
        -- Check if state changed
        if result.state_change or result.transition then
            local transition = result.state_change or result.transition
            
            -- Publish state change
            local state_info = {
                state_machine = "bedroom_presence_monitor",
                current_state = new_state,
                timestamp = timestamp,
                change = transition,
                topic = topic,
                inactivity_info = new_state == "OCCUPIED" and engine:get_inactivity_info() or nil
            }
            
            local state_payload = json.encode(state_info, {indent = true})
            mqtt_client:publish({topic = state_topic, payload = state_payload, qos = 1})
            print(string.format("📤 Published state change to %s: %s -> %s", 
                state_topic, old_state or "?", new_state or "?"))
        else
            print(string.format("  No state change (stayed in %s)", new_state or "?"))
        end
    end)
    
    if not success then
        print(string.format("❌ ERROR processing message on %s: %s", topic, result))
    end
end)

-- Timer check function for ioloop
local function timer_check_function()
    for _, engine in pairs(engines) do
        engine.timer_manager:check_timers()
    end
    socket.sleep(0.1)  -- Check every 100ms
end

    debug_log("Entering main loop...")
    -- Main loop
    print(string.format("Connecting to MQTT broker %s:%d...", args.broker, args.port))
    print("State machine 'bedroom_presence_monitor' running. Listening for messages...")
    print(string.format("State changes will be published to: %s", state_topic))
    print("")
    print("=== State Machine Status ===")
    print(string.format("Current State: %s", engines["home/esp04"]:get_current_state()))
    print(string.format("Waiting for MQTT connection and events..."))
    print("")
    debug_log("Starting MQTT ioloop...")
    
    -- Use ioloop to run MQTT client and timer check
    local ok, err = pcall(function()
        return mqtt.run_ioloop(mqtt_client, timer_check_function)
    end)
    if not ok then
        print(string.format("❌ IOLoop error: %s", tostring(err)))
    end
    
    print("Disconnected from MQTT broker")
end

-- Run main with error handling
io.stderr:write("[DEBUG] About to call xpcall(main, error_handler)\n")
io.stderr:flush()
print("[DEBUG] About to call xpcall(main, error_handler)")
xpcall(main, error_handler)
io.stderr:write("[DEBUG] xpcall returned\n")
io.stderr:flush()
print("[DEBUG] xpcall returned")

