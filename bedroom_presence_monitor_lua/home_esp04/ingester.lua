--[[
Home ESP04 Payload Ingester
Bedroom-specific payload ingester for home/esp04 topics
]]

local json = require("dkjson")

local HomeEsp04PayloadIngester = {}
HomeEsp04PayloadIngester.__index = HomeEsp04PayloadIngester

function HomeEsp04PayloadIngester:new(db, main_topic)
    -- db parameter is ignored for standalone version
    local obj = {
        main_topic = main_topic,
        _schema_map = {
            ["home/esp04/sensors/body"] = {
                topic = "home/esp04/sensors/body",
                is_json = true,
                is_structured = false,
                field_type = "integer",
                topic_type = "event",
                fields = {}
            },
            ["home/esp04/sensors/health"] = {
                topic = "home/esp04/sensors/health",
                is_json = true,
                is_structured = false,
                field_type = "integer",
                topic_type = "state",
                fields = {}
            }
        }
    }
    setmetatable(obj, HomeEsp04PayloadIngester)
    return obj
end

function HomeEsp04PayloadIngester:_convert_value(value, field_type, field_name)
    if value == nil then
        return nil
    end
    
    field_type = string.lower(field_type or "")
    
    if field_type == "integer" then
        return tonumber(value) or 0
    elseif field_type == "number" then
        return tonumber(value) or 0.0
    elseif field_type == "boolean" then
        if type(value) == "boolean" then
            return value
        end
        if type(value) == "string" then
            local lower = string.lower(value)
            return lower == "true" or lower == "1" or lower == "yes" or lower == "on"
        end
        return value ~= nil and value ~= 0
    elseif field_type == "string" then
        return tostring(value)
    else
        return value
    end
end

function HomeEsp04PayloadIngester:ingest(topic, payload, timestamp)
    if not self._schema_map[topic] then
        return {
            error = "Topic not found: " .. topic,
            success = false
        }
    end
    
    local schema_info = self._schema_map[topic]
    local topic_type = schema_info.topic_type
    
    -- Parse payload
    local parsed_data = {}
    local success, result = pcall(function()
        return json.decode(payload)
    end)
    
    if success and type(result) == "table" then
        parsed_data = result
    else
        -- Try to parse as integer directly
        local num = tonumber(payload)
        if num then
            parsed_data = {value = num}
        else
            parsed_data = {value = payload}
        end
    end
    
    -- If it's just a number, wrap it in a table
    if type(parsed_data) == "number" then
        parsed_data = {value = parsed_data}
    end
    
    -- Create instance based on type
    if topic_type == "event" then
        return self:_create_event(topic, parsed_data, schema_info, timestamp)
    elseif topic_type == "state" then
        return self:_create_state_update(topic, parsed_data, schema_info, timestamp)
    else
        return {
            error = "Unknown topic type: " .. topic_type,
            success = false
        }
    end
end

function HomeEsp04PayloadIngester:_create_event(topic, data, schema_info, timestamp)
    -- For body sensor, create event with body value
    if string.find(topic, "body") then
        local instance = {
            topic = topic,
            timestamp = timestamp or os.date("!%Y-%m-%dT%H:%M:%SZ"),
            data = {value = data.value or 0},
            body = tonumber(data.value) or 0
        }
        return {
            type = "event",
            instance = instance,
            event_class = "SensorsBodyEvent",
            success = true
        }
    end
    
    -- For other events
    local instance = {
        topic = topic,
        timestamp = timestamp or os.date("!%Y-%m-%dT%H:%M:%SZ")
    }
    
    if schema_info.is_json then
        instance.data = data
    else
        instance.payload = self:_convert_value(data.value or data, "string", "payload")
    end
    
    return {
        type = "event",
        instance = instance,
        success = true
    }
end

function HomeEsp04PayloadIngester:_create_state_update(topic, data, schema_info, timestamp)
    local field_name = string.match(topic, "([^/]+)$")
    field_name = string.gsub(field_name, "-", "_")
    field_name = string.gsub(field_name, "%.", "_")
    
    -- For health sensor, extract the value
    local value = data.value or 0
    local validated_data = {
        value = self:_convert_value(value, schema_info.field_type or "integer", "value"),
        health = tonumber(value) or 0
    }
    
    return {
        type = "state",
        instance = {
            field_name = field_name,
            data = validated_data,
            topic = topic,
            health = tonumber(value) or 0
        },
        success = true
    }
end

return HomeEsp04PayloadIngester

