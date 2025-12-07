--[[
Helper functions for state machine evaluation
Generic helper functions that work with both dict and object instances
]]

local helpers = {}

-- Safely get a value from either a table or an object
function helpers.safe_get(obj, key, default)
    if type(obj) == "table" then
        return obj[key] or default
    else
        return obj[key] or default
    end
end

-- Get sensor value from instance
function helpers.get_sensor_value(instance, sensor_name, topic)
    -- Try direct attribute/key first
    local value = helpers.safe_get(instance, sensor_name)
    if value ~= nil then
        return tonumber(value)
    end
    
    -- Try data.value if sensor name is in topic
    if string.find(topic, sensor_name) then
        local data = helpers.safe_get(instance, "data", {})
        if type(data) == "table" then
            value = data.value
            if value ~= nil then
                return tonumber(value)
            end
        end
    end
    
    return nil
end

-- Check if instance is a sensor event with the specified value
function helpers.is_sensor_event(instance, sensor_name, value, topic)
    local sensor_value = helpers.get_sensor_value(instance, sensor_name, topic)
    return sensor_value == value
end

-- Check if topic matches a pattern
function helpers.matches_topic(topic, instance, pattern)
    if string.find(topic, pattern) then
        return true
    end
    local instance_topic = helpers.safe_get(instance, "topic", "")
    if instance_topic and string.find(tostring(instance_topic), pattern) then
        return true
    end
    return false
end

-- Check if event is a timer trigger
function helpers.is_timer_trigger(event, trigger_names)
    local trigger = helpers.safe_get(event, "trigger")
    if not trigger then
        return false
    end
    for _, name in ipairs(trigger_names) do
        if trigger == name then
            return true
        end
    end
    return false
end

-- Check if health value is unhealthy
function helpers.is_health_unhealthy(health_value, threshold)
    if health_value == 0 then
        return true  -- Critical
    end
    if threshold and health_value < threshold then
        return true  -- Below threshold
    end
    return false
end

-- Create evaluation context with helper functions
function helpers.create_evaluation_context(instance, topic, state, context_vars)
    return {
        instance = instance,
        topic = topic,
        state = state or "",
        context_vars = context_vars or {},
        is_sensor_event = function(sensor, val)
            return helpers.is_sensor_event(instance, sensor, val, topic)
        end,
        get_sensor_value = function(sensor)
            return helpers.get_sensor_value(instance, sensor, topic)
        end,
        matches_topic = function(pattern)
            return helpers.matches_topic(topic, instance, pattern)
        end,
        is_timer = function(...)
            local triggers = {...}
            return helpers.is_timer_trigger(instance, triggers)
        end,
        is_health_unhealthy = function(min_bytes)
            local health = helpers.get_sensor_value(instance, "health", topic) or 0
            return helpers.is_health_unhealthy(health, min_bytes)
        end
    }
end

return helpers

