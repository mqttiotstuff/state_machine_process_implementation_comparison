--[[
Module Resolution Helper for Lua Bundler
Provides transparent module loading for bundled applications

Usage:
    local setup_modules = require("lua_bundler.templates.setup_modules")
    setup_modules.setup_aliases({
        ["mqtt"] = "deps.mqtt.init",
        ["dkjson"] = "deps.dkjson",
    })
]]

local setup_modules = {}

-- Module alias storage
local aliases = {}

--[[
Setup module aliases
Maps short module names to embedded names (used by luastatic)

Parameters:
    alias_map: Table mapping short names to embedded names
        Example: { ["mqtt"] = "deps.mqtt.init", ["dkjson"] = "deps.dkjson" }
]]
function setup_modules.setup_aliases(alias_map)
    aliases = alias_map or {}
    
    for short_name, embedded_name in pairs(aliases) do
        package.preload[short_name] = function()
            return require(embedded_name)
        end
    end
end

--[[
Try to load a C extension
Supports both static linking (in binary) and dynamic loading (.so file)

Parameters:
    module_name: Name of the module (e.g., "socket.core")
    init_function: Name of the init function (e.g., "luaopen_socket_core")
    possible_paths: Array of possible .so file paths (for dynamic loading)
]]
function setup_modules.try_load_c_extension(module_name, init_function, possible_paths)
    -- Check if already loaded
    if package.loaded[module_name] then
        return package.loaded[module_name]
    end
    
    -- Try require first (if installed system-wide)
    local ok, mod = pcall(function() return require(module_name) end)
    if ok and mod then
        return mod
    end
    
    -- Try dynamic loading from possible paths
    possible_paths = possible_paths or {}
    for _, path in ipairs(possible_paths) do
        local ok, loader = pcall(function()
            return package.loadlib(path, init_function)
        end)
        if ok and loader then
            local success, mod = pcall(loader)
            if success and mod then
                package.loaded[module_name] = mod
                return mod
            end
        end
    end
    
    return nil
end

--[[
Setup C extension with fallback
Tries to load C extension, provides helpful error if not found

Parameters:
    module_name: Name of the module
    init_function: Name of the init function
    possible_paths: Array of possible .so file paths
    error_message: Custom error message if not found
]]
function setup_modules.setup_c_extension(module_name, init_function, possible_paths, error_message)
    local mod = setup_modules.try_load_c_extension(module_name, init_function, possible_paths)
    
    if mod then
        return mod
    else
        error(error_message or 
            string.format("C extension '%s' not found. " ..
                         "For standalone binary, ensure it's statically linked " ..
                         "or provide the .so file.", module_name))
    end
end

--[[
Get module alias
Returns the embedded name for a short module name
]]
function setup_modules.get_alias(short_name)
    return aliases[short_name]
end

--[[
List all configured aliases
Returns a table of all configured module aliases
]]
function setup_modules.list_aliases()
    local result = {}
    for short_name, embedded_name in pairs(aliases) do
        result[short_name] = embedded_name
    end
    return result
end

return setup_modules

