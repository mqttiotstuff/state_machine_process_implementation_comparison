--[[
Generic State Machine Core
Provides core state machine classes: State, Transition, Timer, Action, EventHandler
]]

local StateMachine = {}
StateMachine.__index = StateMachine

-- Exceptions
StateMachineError = {}
StateMachineError.__index = StateMachineError

function StateMachineError:new(message)
    local obj = {message = message}
    setmetatable(obj, StateMachineError)
    return obj
end

function StateMachineError:__tostring()
    return "StateMachineError: " .. tostring(self.message)
end

InvalidStateError = {}
InvalidStateError.__index = InvalidStateError
setmetatable(InvalidStateError, {__index = StateMachineError})

function InvalidStateError:new(message)
    local obj = {message = message}
    setmetatable(obj, InvalidStateError)
    return obj
end

InvalidTransitionError = {}
InvalidTransitionError.__index = InvalidTransitionError
setmetatable(InvalidTransitionError, {__index = StateMachineError})

function InvalidTransitionError:new(message)
    local obj = {message = message}
    setmetatable(obj, InvalidTransitionError)
    return obj
end

-- State class
local State = {}
State.__index = State

function State:new(name, description, initial)
    local obj = {
        name = name,
        description = description or "",
        expression = "",
        initial = initial or false
    }
    setmetatable(obj, State)
    return obj
end

-- Transition class
local Transition = {}
Transition.__index = Transition

function Transition:new(from_state, to_state, event_class, condition)
    local obj = {
        from_state = from_state,
        to_state = to_state,
        event_class = event_class,
        condition = condition or nil,
        description = nil,
        timer_name = nil,
        actions = {}
    }
    setmetatable(obj, Transition)
    return obj
end

-- Timer class
local Timer = {}
Timer.__index = Timer

function Timer:new(name, state, duration_seconds, trigger_transition)
    local obj = {
        name = name,
        state = state,
        duration_seconds = duration_seconds,
        trigger_transition = trigger_transition,
        reset_condition = nil,
        check_condition = nil,
        description = nil,
        event_data = {}
    }
    setmetatable(obj, Timer)
    return obj
end

-- Action class
local Action = {}
Action.__index = Action

function Action:new(action_type, condition, params)
    local obj = {
        type = action_type,
        condition = condition or nil,
        params = params or {}
    }
    setmetatable(obj, Action)
    return obj
end

-- EventHandler class
local EventHandler = {}
EventHandler.__index = EventHandler

function EventHandler:new(event_class, condition)
    local obj = {
        event_class = event_class,
        condition = condition or nil,
        actions = {},
        description = nil
    }
    setmetatable(obj, EventHandler)
    return obj
end

-- StateMachine class
function StateMachine:new(name, main_topic)
    local obj = {
        name = name,
        main_topic = main_topic,
        states = {},
        transitions = {},
        timers = {},
        event_handlers = {},
        context_variables = {},
        current_state = nil,
        state_history = {},
        message_history = {}
    }
    setmetatable(obj, StateMachine)
    return obj
end

function StateMachine:add_state(state)
    table.insert(self.states, state)
    if state.initial and not self.current_state then
        self.current_state = state.name
    end
end

function StateMachine:add_transition(transition)
    table.insert(self.transitions, transition)
end

function StateMachine:add_timer(timer)
    table.insert(self.timers, timer)
end

function StateMachine:add_event_handler(handler)
    table.insert(self.event_handlers, handler)
end

function StateMachine:set_context_variable(key, value)
    self.context_variables[key] = value
end

function StateMachine:get_current_state()
    return self.current_state
end

function StateMachine:get_states()
    return self.states
end

function StateMachine:get_transitions()
    return self.transitions
end

function StateMachine:get_timers()
    return self.timers
end

function StateMachine:get_event_handlers()
    return self.event_handlers
end

function StateMachine:process_event(instance, event_class, evaluation_context)
    -- Find matching transition
    local current_state = self:get_current_state()
    if not current_state then
        return nil
    end
    
    for _, transition in ipairs(self.transitions) do
        if transition.from_state == current_state then
            -- Check event class match
            local matches = self:_matches_event_class(transition.event_class, event_class)
            if not matches then
                -- Continue to next transition
            else
                -- Check condition if present
                local condition_ok = true
                if transition.condition then
                    condition_ok = self:_evaluate_condition(transition.condition, evaluation_context)
                end
                
                if condition_ok then
                    -- Transition matches!
                    local old_state = current_state
                    self.current_state = transition.to_state
                    
                    -- Add to history
                    table.insert(self.state_history, {
                        old_state = old_state,
                        new_state = transition.to_state,
                        timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ"),
                        event_class = event_class
                    })
                    
                    -- Limit history size
                    if #self.state_history > 50 then
                        table.remove(self.state_history, 1)
                    end
                    
                    return {
                        old_state = old_state,
                        new_state = transition.to_state,
                        transition = transition,
                        actions = transition.actions
                    }
                end
            end
        end
    end
    
    return nil
end

function StateMachine:_matches_event_class(handler_class, event_class)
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

function StateMachine:_evaluate_condition(condition, context)
    if not condition then
        return true
    end
    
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

-- Export
return {
    StateMachine = StateMachine,
    State = State,
    Transition = Transition,
    Timer = Timer,
    Action = Action,
    EventHandler = EventHandler,
    StateMachineError = StateMachineError,
    InvalidStateError = InvalidStateError,
    InvalidTransitionError = InvalidTransitionError
}

