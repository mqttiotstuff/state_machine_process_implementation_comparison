--[[
Timer Manager for State Machine
Manages timers based on state machine configuration
]]

local socket = require("socket")
local helpers = require("lib_state_machine.helpers")

local TimerManager = {}
TimerManager.__index = TimerManager

function TimerManager:new(state_machine, on_timer_callback, evaluation_context_creator)
    local obj = {
        state_machine = state_machine,
        active_timers = {},
        timer_data = {},
        on_timer_callback = on_timer_callback,
        evaluation_context_creator = evaluation_context_creator
    }
    setmetatable(obj, TimerManager)
    return obj
end

function TimerManager:start_timer(timer_name, timers)
    -- Find timer
    local timer = nil
    for _, t in ipairs(timers) do
        if t.name == timer_name then
            timer = t
            break
        end
    end
    
    if not timer then
        return
    end
    
    -- Check if timer applies to current state
    if self.state_machine:get_current_state() ~= timer.state then
        return
    end
    
    -- Check if already active
    if self.active_timers[timer_name] then
        return
    end
    
    -- Check check_condition if present
    if timer.check_condition then
        local context = self:_get_timer_context()
        if not self:_evaluate_condition(timer.check_condition, context) then
            return
        end
    end
    
    -- Start timer
    local expires_at = socket.gettime() + timer.duration_seconds
    self.active_timers[timer_name] = {
        timer = timer,
        expires_at = expires_at,
        start_time = socket.gettime()
    }
    
    print(string.format("⏱ Started timer: %s (expires in %ds)", timer_name, timer.duration_seconds))
end

function TimerManager:stop_timer(timer_name)
    self.active_timers[timer_name] = nil
    self.timer_data[timer_name] = nil
end

function TimerManager:reset_timer(timer_name, timers)
    self:stop_timer(timer_name)
    self:start_timer(timer_name, timers)
end

function TimerManager:cancel_timer(timer_name)
    self:stop_timer(timer_name)
end

function TimerManager:cancel_all_timers()
    self.active_timers = {}
    self.timer_data = {}
end

function TimerManager:is_active(timer_name)
    return self.active_timers[timer_name] ~= nil
end

function TimerManager:check_timers()
    local now = socket.gettime()
    local expired = {}
    
    for name, timer_state in pairs(self.active_timers) do
        if now >= timer_state.expires_at then
            -- Check if state still matches
            if self.state_machine:get_current_state() == timer_state.timer.state then
                table.insert(expired, timer_state.timer)
            end
            self.active_timers[name] = nil
        end
    end
    
    -- Fire expired timers
    for _, timer in ipairs(expired) do
        self:_trigger_timer(timer)
    end
    
    return #expired
end

function TimerManager:_trigger_timer(timer)
    -- Create timer event
    local timer_event = {
        topic = "timer/" .. timer.name,
        timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ"),
        trigger = timer.name
    }
    
    -- Merge event_data
    if timer.event_data then
        for k, v in pairs(timer.event_data) do
            timer_event[k] = v
        end
    end
    
    -- Ensure trigger is set
    timer_event.trigger = timer.name
    
    print(string.format("⏰ Timer '%s' fired!", timer.name))
    
    -- Process transition
    local eval_context = self:_create_evaluation_context(timer_event, "timer/" .. timer.name)
    local transition_info = self.state_machine:process_event(
        timer_event,
        "*Event",
        eval_context
    )
    
    if transition_info and self.on_timer_callback then
        self.on_timer_callback(timer.name, transition_info)
    end
end

function TimerManager:start_timers_for_state(state_name)
    local timers = self.state_machine:get_timers()
    local context_vars = self.state_machine.context_variables
    local current_state = self.state_machine:get_current_state()
    
        for _, timer in ipairs(timers) do
            if timer.state == state_name then
                -- Check check_condition if present
                local should_start = true
                if timer.check_condition then
                    local context = self:_get_timer_context()
                    should_start = self:_evaluate_condition(timer.check_condition, context)
                end
                if should_start then
                    self:start_timer(timer.name, timers)
                end
            end
        end
end

function TimerManager:stop_timers_for_state(state_name)
    local timers = self.state_machine:get_timers()
    for _, timer in ipairs(timers) do
        if timer.state == state_name then
            self:stop_timer(timer.name)
        end
    end
end


function TimerManager:_evaluate_condition(condition, context)
    -- Simple condition evaluation using load()
    -- In production, you might want a more sophisticated evaluator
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

function TimerManager:_create_evaluation_context(instance, topic)
    if self.evaluation_context_creator then
        return self.evaluation_context_creator(instance, topic)
    end
    return helpers.create_evaluation_context(
        instance,
        topic,
        self.state_machine:get_current_state(),
        self.state_machine.context_variables
    )
end

function TimerManager:_get_timer_context()
    local context = {}
    for k, v in pairs(self.state_machine.context_variables) do
        context[k] = v
    end
    context.now = socket.gettime()
    context.datetime = {
        now = function() return socket.gettime() end
    }
    -- Add timer_data
    context.timer_data = self.timer_data
    return context
end

return TimerManager

