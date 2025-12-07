# Timer System Refactoring Summary

## Overview

The timer system has been refactored to use a generic `TimerManager` and integrated into the state machine description, making the implementation DRY (Don't Repeat Yourself) and more maintainable.

## Changes Made

### 1. **Generic Timer System** (`timer_manager.py`)
   - Created `TimerManager` class that handles all timer operations
   - Thread-safe timer management using RLock
   - Supports condition-based timer control
   - Automatic timer cleanup on state changes

### 2. **State Machine Model Updates** (`state_machine.py`)
   - Added `Timer` dataclass for timer configuration
   - Added `timers` field to `StateMachine`
   - Added `timer_name` field to `Transition` for timer-triggered transitions
   - Added validation for timer configurations

### 3. **State Machine Builder Updates** (`state_machine_builder.py`)
   - Updated to build timers from configuration
   - Handles timer definitions in state machine config

### 4. **State Machine Engine Refactoring** (`state_machine_engine.py`)
   - **Removed** duplicate timer code:
     - `_check_inactivity_timeout()` - removed
     - `_trigger_timeout_transition()` - removed
     - `_schedule_timeout_check()` - removed
     - `_trigger_empty_transition()` - removed
     - `_schedule_empty_delay()` - removed
     - `_cancel_empty_delay()` - removed
     - Manual `timeout_timer` and `empty_delay_timer` management - removed
   
   - **Added** TimerManager integration:
     - `TimerManager` instance created in `__init__`
     - Timer callbacks integrated with existing callback system
     - Automatic timer start/stop on state changes
     - Event-driven timer resets using TimerManager methods

### 5. **State Machine Configuration** (`main.py`)
   - Added `timers` section with timer definitions
   - Timers are now declaratively configured:
     - `inactivity_timeout`: 30-second timeout for no movement
     - `empty_delay`: 30-second delay before EMPTY transition
   - Timer conditions and event data defined in config

## Code Reduction

**Before**: ~200 lines of manual timer management code
**After**: ~50 lines using TimerManager + timer configuration

**Removed**:
- 6 manual timer methods
- Manual timer thread management
- Duplicate timer cancellation logic
- Manual timer state tracking

**Added**:
- Generic TimerManager (reusable for any state machine)
- Declarative timer configuration
- Automatic state-based timer management

## Benefits

1. **DRY Principle**: Timer logic is centralized in TimerManager
2. **Reusability**: TimerManager can be used by any state machine
3. **Maintainability**: Timer configuration is declarative and easy to modify
4. **Thread Safety**: All timer operations are thread-safe via RLock
5. **Extensibility**: Easy to add new timers by adding to configuration

## Timer Management Flow

### State-Based (Automatic)
1. When state changes → `stop_timers_for_state(old_state)`
2. When entering new state → `start_timers_for_state(new_state, context)`
3. Timers defined for that state are automatically started

### Event-Based (Manual)
1. Body=1 detected → Reset inactivity timeout timer
2. Body=0 detected → Start empty delay timer
3. Body=1 during delay → Cancel empty delay, reset inactivity timeout

## Timer Configuration Example

```json
{
    "timers": [
        {
            "name": "inactivity_timeout",
            "state": "OCCUPIED",
            "duration_seconds": 30,
            "trigger_transition": "OCCUPIED->EMPTY",
            "check_condition": "timer_data.get('last_body_detection_time') is None or (now - timer_data.get('last_body_detection_time', now)).total_seconds() >= 30",
            "event_data": {
                "body": 0,
                "data": {"value": 0},
                "trigger": "inactivity_timeout"
            }
        }
    ]
}
```

## Migration Notes

- Old timer parameters (`inactivity_timeout_seconds`, `empty_delay_seconds`) are still accepted for backward compatibility
- Timer durations are now read from state machine configuration
- Callbacks (`on_timeout_callback`, `on_empty_delay_callback`) still work the same way
- All existing functionality is preserved

## Future Improvements

1. Remove backward compatibility parameters once fully migrated
2. Add timer visualization/debugging tools
3. Support for recurring timers
4. Timer groups for coordinated behavior

