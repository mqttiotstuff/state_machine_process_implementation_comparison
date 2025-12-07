--[[
State Machine Engine
Processes MQTT messages and maintains state machine state
]]

local socket = require("socket")
local helpers = require("lib_state_machine.helpers")
local TimerManager = require("lib_state_machine.timer_manager")

local StateMachineEngine = {}
StateMachineEngine.__index = StateMachineEngine

function StateMachineEngine:new(state_machine, ingester, inactivity_timeout_seconds, empty_delay_seconds, on_timeout_callback, on_empty_delay_callback)
    local obj = {
        state_machine = state_machine,
        ingester = ingester,
        message_history = {},
        inactivity_timeout = inactivity_timeout_seconds or 300,
        empty_delay = empty_delay_seconds or 30,
        context = {},
        on_timeout_callback = on_timeout_callback,
        on_empty_delay_callback = on_empty_delay_callback
    }
    
    -- Initialize context from state machine
    if state_machine.context_variables then
        for k, v in pairs(state_machine.context_variables) do
            obj.context[k] = v
        end
    end
    
    -- Ensure pending_empty_transition exists
    if not obj.context.pending_empty_transition then
        obj.context.pending_empty_transition = false
    end
    
    -- Initialize timer manager
    local function timer_callback(timer_name, transition_info)
        if timer_name == "inactivity_timeout" and obj.on_timeout_callback then
            obj.on_timeout_callback(transition_info)
        elseif timer_name == "empty_delay" and obj.on_empty_delay_callback then
            obj.on_empty_delay_callback(transition_info)
        end
    end
    
    obj.timer_manager = TimerManager:new(
        state_machine,
        timer_callback,
        function(instance, topic)
            return obj:_create_evaluation_context(instance, topic)
        end
    )
    
    setmetatable(obj, StateMachineEngine)
    return obj
end

function StateMachineEngine:get_current_state()
    return self.state_machine:get_current_state()
end

function StateMachineEngine:process_message(topic, payload, timestamp)
    -- Ingest payload
    local result = self.ingester:ingest(topic, payload, timestamp)
    
    if not result.success then
        return {
            type = "error",
            processed = false,
            error = result.error
        }
    end
    
    -- Process through state machine
    local old_state = self.state_machine:get_current_state()
    local instance = result.instance
    local event_class = result.type == "event" and (result.event_class or "*Event") or "*Event"
    
    -- Create evaluation context
    local eval_context = self:_create_evaluation_context(instance, topic)
    
    -- Process event
    local transition_info = self.state_machine:process_event(instance, event_class, eval_context)
    
    local new_state = self.state_machine:get_current_state()
    
    -- Handle state change
    if transition_info and old_state ~= new_state then
        -- Stop timers for old state, start timers for new state
        if old_state and new_state then
            self.timer_manager:stop_timers_for_state(old_state)
            self.timer_manager:start_timers_for_state(new_state)
        end
        
        -- Execute transition actions
        if transition_info.actions then
            self:_execute_actions(transition_info.actions, topic, instance, transition_info)
        end
    end
    
    -- Execute event handlers
    self:_execute_event_handlers(instance, event_class, topic)
    
    -- Add to history
    table.insert(self.message_history, {
        topic = topic,
        payload = payload,
        timestamp = timestamp,
        state = new_state
    })
    
    -- Limit history size
    if #self.message_history > 100 then
        table.remove(self.message_history, 1)
    end
    
    return {
        type = result.type,
        processed = true,
        state_change = transition_info,
        transition = transition_info
    }
end

function StateMachineEngine:_create_evaluation_context(instance, topic)
    return helpers.create_evaluation_context(
        instance,
        topic,
        self.state_machine:get_current_state(),
        self.context
    )
end

function StateMachineEngine:_execute_actions(actions, topic, instance, transition)
    for _, action in ipairs(actions) do
        -- Check condition if present
        local should_execute = true
        if action.condition then
            local context = self:_get_action_context(topic, instance, transition)
            should_execute = self:_evaluate_condition(action.condition, context)
        end
        
        if should_execute then
            -- Execute action
            if action.type == "set_flag" then
                for flag_name, flag_value in pairs(action.params) do
                    self.context[flag_name] = flag_value
                end
            elseif action.type == "update_context" then
                for key, value in pairs(action.params) do
                    self.context[key] = value
                end
            elseif action.type == "cancel_timer" then
                local timers = action.params.timers or {}
                for _, timer_name in ipairs(timers) do
                    self.timer_manager:cancel_timer(timer_name)
                end
            elseif action.type == "reset_timer" then
                local timers = action.params.timers or {}
                local all_timers = self.state_machine:get_timers()
                for _, timer_name in ipairs(timers) do
                    self.timer_manager:reset_timer(timer_name, all_timers)
                end
            elseif action.type == "trigger_transition" then
                -- Trigger a transition manually
                local event = action.params.event
                local event_class = action.params.event_class or "*Event"
                local eval_context = self:_create_evaluation_context(event, event.topic or topic)
                self.state_machine:process_event(event, event_class, eval_context)
            end
        end
    end
end

function StateMachineEngine:_execute_event_handlers(instance, event_class, topic)
    local handlers = self.state_machine:get_event_handlers()
    local current_state = self.state_machine:get_current_state()
    
    for _, handler in ipairs(handlers) do
        -- Check event class match
        local matches_class = self:_matches_event_class(handler.event_class, event_class)
        if matches_class then
            -- Check condition if present
            local condition_ok = true
            if handler.condition then
                local eval_context = self:_create_evaluation_context(instance, topic)
                condition_ok = self:_evaluate_condition(handler.condition, eval_context)
            end
            
            if condition_ok then
                -- Execute actions
                if handler.actions then
                    self:_execute_actions(handler.actions, topic, instance, nil)
                end
            end
        end
    end
end

function StateMachineEngine:_matches_event_class(handler_class, event_class)
    if handler_class:sub(1, 1) == "*" then
        local pattern = handler_class:sub(2)
        return event_class:sub(-#pattern) == pattern
    elseif handler_class:sub(-1) == "*" then
        local pattern = handler_class:sub(1, -2)
        return event_class:sub(1, #pattern) == pattern
    else
        return handler_class == event_class
    end
end

function StateMachineEngine:_get_action_context(topic, instance, transition)
    return {
        topic = topic,
        instance = instance,
        transition = transition or {},
        state = self.state_machine:get_current_state(),
        context_vars = self.context,
        is_sensor_event = function(sensor, val)
            return helpers.is_sensor_event(instance, sensor, val, topic)
        end,
        get_sensor_value = function(sensor)
            return helpers.get_sensor_value(instance, sensor, topic)
        end,
        matches_topic = function(pattern)
            return helpers.matches_topic(topic, instance, pattern)
        end
    }
end

function StateMachineEngine:_evaluate_condition(condition, context)
    local func, err = load("return " .. condition, "condition", "t", context)
    if not func then
        print("Warning: Failed to evaluate condition: " .. tostring(err))
        return false
    end
    local success, result = pcall(func)
    if not success then
        print("Warning: Condition evaluation error: " .. tostring(result))
        return false
    end
    return result == true
end

function StateMachineEngine:get_inactivity_info()
    -- Return inactivity timeout information
    return {
        remaining_seconds = nil  -- Would need timer state to calculate
    }
end

return StateMachineEngine

