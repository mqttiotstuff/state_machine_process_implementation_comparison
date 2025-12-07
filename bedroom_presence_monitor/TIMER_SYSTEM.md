# Generic Timer System for State Machines

This document describes the generic timer system integrated into the state machine framework.

## Overview

The timer system allows you to define timers declaratively in the state machine configuration. Timers can automatically trigger state transitions after a specified duration, making it easy to implement time-based behaviors like inactivity timeouts, delays, and scheduled transitions.

## Timer Configuration

Timers are defined in the `timers` section of the state machine configuration:

```json
{
    "timers": [
        {
            "name": "timer_name",
            "state": "STATE_NAME",
            "duration_seconds": 30,
            "trigger_transition": "transition_identifier",
            "check_condition": "optional_python_expression",
            "reset_condition": "optional_python_expression",
            "description": "Timer description",
            "event_data": {
                "key": "value"
            }
        }
    ]
}
```

### Timer Fields

- **name** (required): Unique identifier for the timer
- **state** (required): State name this timer applies to (timer only active when in this state)
- **duration_seconds** (required): Timer duration in seconds (float)
- **trigger_transition** (required): Identifier for the transition to trigger (can be transition name or event type)
- **check_condition** (optional): Python expression - if False, timer won't start/check
- **reset_condition** (optional): Python expression - if True, timer resets when condition is met
- **description** (optional): Human-readable description
- **event_data** (optional): Data to include in the event when timer triggers

## Integration with Transitions

Transitions can reference timers using the `timer_name` field:

```json
{
    "from_state": "OCCUPIED",
    "to_state": "EMPTY",
    "event_class": "*Event",
    "condition": "...",
    "timer_name": "empty_delay",
    "description": "Transition that can be triggered by timer"
}
```

When a timer expires, it creates an event with the `event_data` from the timer configuration and attempts to match it against transitions. The transition's condition is evaluated against this timer event.

## Example: Bedroom Presence Monitor

The bedroom presence monitor uses two timers:

### 1. Inactivity Timeout Timer

```json
{
    "name": "inactivity_timeout",
    "state": "OCCUPIED",
    "duration_seconds": 30,
    "trigger_transition": "timeout",
    "description": "Inactivity timeout - transitions to EMPTY if no movement detected for 30 seconds",
    "event_data": {
        "body": 0,
        "data": {"value": 0},
        "trigger": "inactivity_timeout"
    }
}
```

This timer:
- Only active when state is "OCCUPIED"
- Triggers after 30 seconds
- Creates an event with `body=0` and `trigger="inactivity_timeout"`
- Matches the transition condition for OCCUPIED → EMPTY

### 2. Empty Delay Timer

```json
{
    "name": "empty_delay",
    "state": "OCCUPIED",
    "duration_seconds": 30,
    "trigger_transition": "delay",
    "description": "Empty delay - waits 30 seconds before transitioning to EMPTY when body sensor reports 0",
    "event_data": {
        "body": 0,
        "data": {"value": 0},
        "trigger": "empty_delay"
    }
}
```

This timer:
- Only active when state is "OCCUPIED"
- Triggers after 30 seconds
- Creates an event with `body=0` and `trigger="empty_delay"`
- Matches the transition condition for OCCUPIED → EMPTY

## Timer Manager API

The `TimerManager` class provides the following methods:

### Starting Timers

```python
# Start all timers for a state
timer_manager.start_timers_for_state("OCCUPIED", context={"last_body_detection_time": datetime.now()})

# Reset a specific timer
timer_manager.reset_timer("empty_delay", context={"body_detected": False})
```

### Stopping Timers

```python
# Stop all timers for a state
timer_manager.stop_timers_for_state("OCCUPIED")

# Cancel a specific timer
timer_manager.cancel_timer("empty_delay")

# Cancel all timers
timer_manager.cancel_all_timers()
```

### Getting Timer Information

```python
# Get info for a specific timer
info = timer_manager.get_timer_info("empty_delay")
# Returns: {"active": True, "started_at": "...", "elapsed_seconds": 15.5, "remaining_seconds": 14.5, "duration_seconds": 30}

# Get info for all timers
all_info = timer_manager.get_timer_info()
```

## Condition Expressions

Timer conditions use Python expressions with the following context:

- `state`: Current state name
- `timer_data`: Dictionary with timer-specific data (e.g., `{"last_body_detection_time": datetime, ...}`)
- Standard Python functions: `hasattr`, `getattr`, `isinstance`, `len`, `bool`, `int`, `float`, `str`, `dict`, `list`, `type`
- `datetime`: Available for time calculations

### Example Conditions

```python
# Only start timer if body detection time exists
"check_condition": "timer_data.get('last_body_detection_time') is not None"

# Reset timer if body detected
"reset_condition": "timer_data.get('body_detected') == True"

# Check if inactivity timeout reached
"check_condition": "(datetime.now() - timer_data.get('last_body_detection_time', datetime.now())).total_seconds() >= 30"
```

## Implementation Notes

1. **Thread Safety**: TimerManager uses RLock for thread-safe operations
2. **Daemon Threads**: Timer threads are daemon threads, so they won't prevent program exit
3. **Automatic Cleanup**: Timers are automatically cancelled when state changes
4. **Event Matching**: Timer events are matched against transitions using the same condition evaluation as regular events

## Future Enhancements

Potential improvements to the timer system:

1. **Recurring Timers**: Support for timers that restart automatically
2. **Timer Groups**: Group timers together for coordinated behavior
3. **Timer Dependencies**: Timers that depend on other timers
4. **Conditional Duration**: Dynamic timer duration based on conditions
5. **Timer History**: Track timer trigger history for debugging

## Usage in State Machine Engine

The `StateMachineEngine` can be extended to use `TimerManager`:

```python
from timer_manager import TimerManager

# In StateMachineEngine.__init__
self.timer_manager = TimerManager(
    state_machine=self.state_machine,
    on_timer_callback=self._on_timer_triggered
)

# When state changes
def _on_state_changed(self, old_state, new_state):
    self.timer_manager.stop_timers_for_state(old_state)
    self.timer_manager.start_timers_for_state(new_state, context=self._get_timer_context())
```

This provides a clean separation between timer configuration (in state machine definition) and timer implementation (in TimerManager).

