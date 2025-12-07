--[[
Bedroom Presence Monitor State Machine Configuration
Bedroom-specific state machine definition
]]

local StateMachine = require("lib_state_machine.state_machine")
local socket = require("socket")

local function build_state_machine()
    local sm = StateMachine.StateMachine:new("bedroom_presence_monitor", "home/esp04")
    
    -- Set context variables
    sm:set_context_variable("min_healthy_memory_bytes", 2000)
    sm:set_context_variable("pending_empty_transition", false)
    sm:set_context_variable("last_body_detection_time", nil)
    
    -- Define states
    sm:add_state(StateMachine.State:new("EMPTY", "Bedroom is empty - no body detected", true))
    sm:add_state(StateMachine.State:new("OCCUPIED", "Bedroom is occupied - body detected", false))
    sm:add_state(StateMachine.State:new("UNKNOWN", "Device health issue or no recent data", false))
    
    -- Define transitions
    -- EMPTY -> OCCUPIED
    sm:add_transition(StateMachine.Transition:new(
        "EMPTY",
        "OCCUPIED",
        "*Event",
        "is_sensor_event('body', 1)"
    ))
    
    -- OCCUPIED -> EMPTY (timer triggered)
    sm:add_transition(StateMachine.Transition:new(
        "OCCUPIED",
        "EMPTY",
        "*Event",
        "is_timer('inactivity_timeout', 'empty_delay', 'immediate_empty')"
    ))
    
    -- EMPTY -> UNKNOWN
    sm:add_transition(StateMachine.Transition:new(
        "EMPTY",
        "UNKNOWN",
        "*Event",
        "is_sensor_event('health', 0)"
    ))
    
    -- OCCUPIED -> UNKNOWN
    sm:add_transition(StateMachine.Transition:new(
        "OCCUPIED",
        "UNKNOWN",
        "*Event",
        "is_sensor_event('health', 0)"
    ))
    
    -- UNKNOWN -> EMPTY
    sm:add_transition(StateMachine.Transition:new(
        "UNKNOWN",
        "EMPTY",
        "*Event",
        "is_sensor_event('health', 1) and (get_sensor_value('body') == nil or is_sensor_event('body', 0))"
    ))
    
    -- UNKNOWN -> OCCUPIED
    sm:add_transition(StateMachine.Transition:new(
        "UNKNOWN",
        "OCCUPIED",
        "*Event",
        "is_sensor_event('health', 1) and is_sensor_event('body', 1)"
    ))
    
    -- Define timers
    sm:add_timer(StateMachine.Timer:new(
        "inactivity_timeout",
        "OCCUPIED",
        30,
        "OCCUPIED->EMPTY"
    ))
    
    -- Set timer event_data
    local inactivity_timer = sm.timers[#sm.timers]
    inactivity_timer.event_data = {
        body = 0,
        data = {value = 0},
        trigger = "inactivity_timeout"
    }
    inactivity_timer.description = "Inactivity timeout - transitions to EMPTY if no movement detected for 30 seconds"
    
    sm:add_timer(StateMachine.Timer:new(
        "empty_delay",
        "OCCUPIED",
        30,
        "OCCUPIED->EMPTY"
    ))
    
    local empty_delay_timer = sm.timers[#sm.timers]
    empty_delay_timer.event_data = {
        body = 0,
        data = {value = 0},
        trigger = "empty_delay"
    }
    empty_delay_timer.description = "Empty delay - waits 30 seconds before transitioning to EMPTY when body sensor reports 0"
    
    -- Define event handlers
    -- Body=1 handler
    local body1_handler = StateMachine.EventHandler:new("*Event", "is_sensor_event('body', 1)")
    body1_handler.description = "Body sensor detected movement (body=1)"
    body1_handler.actions = {
        StateMachine.Action:new("set_flag", nil, {pending_empty_transition = false}),
        StateMachine.Action:new("cancel_timer", nil, {timers = {"empty_delay"}}),
        StateMachine.Action:new("update_context", nil, {last_body_detection_time = "socket.gettime()"}),
        StateMachine.Action:new("reset_timer", "state == 'OCCUPIED' and not pending_empty_transition", {timers = {"inactivity_timeout"}})
    }
    sm:add_event_handler(body1_handler)
    
    -- Body=0 handler
    local body0_handler = StateMachine.EventHandler:new("*Event", "is_sensor_event('body', 0)")
    body0_handler.description = "Body sensor no movement (body=0)"
    body0_handler.actions = {
        StateMachine.Action:new("set_flag", "state == 'OCCUPIED' and pending_empty_transition", {pending_empty_transition = false}),
        StateMachine.Action:new("cancel_timer", "state == 'OCCUPIED' and pending_empty_transition", {timers = {"empty_delay"}}),
        StateMachine.Action:new("set_flag", "state == 'OCCUPIED' and not pending_empty_transition", {pending_empty_transition = true}),
        StateMachine.Action:new("cancel_timer", "state == 'OCCUPIED' and not pending_empty_transition", {timers = {"inactivity_timeout"}}),
        StateMachine.Action:new("reset_timer", "state == 'OCCUPIED' and not pending_empty_transition", {timers = {"empty_delay"}})
    }
    sm:add_event_handler(body0_handler)
    
    return sm
end

return {
    build_state_machine = build_state_machine
}

