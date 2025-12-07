# Action DSL Guide

## Overview

The Action DSL provides a **Pythonic, type-safe** way to define actions in state machines, replacing dictionary-based definitions with fluent, readable Python code.

## Before vs After

### Before (Dictionary-Based)
```python
actions=[
    {
        "type": "set_flag",
        "condition": "not matches_topic('health')",
        "params": {"pending_empty_transition": False}
    },
    {
        "type": "cancel_timer",
        "condition": "not matches_topic('health')",
        "params": {"timers": ["empty_delay"]}
    }
]
```

### After (Python DSL)
```python
actions=actions(
    Action.set_flag(pending_empty_transition=False)
        .when("not matches_topic('health')"),
    Action.cancel_timer("empty_delay")
        .when("not matches_topic('health')")
)
```

## Benefits

### 1. **Type Safety**
- ✅ IDE autocomplete for action types
- ✅ Type checking for parameters
- ✅ Compile-time validation

### 2. **Readability**
- ✅ Clear, Pythonic syntax
- ✅ Self-documenting code
- ✅ Easier to understand intent

### 3. **Maintainability**
- ✅ Easier to refactor
- ✅ Better IDE support
- ✅ Less error-prone

### 4. **Consistency**
- ✅ Consistent API across all actions
- ✅ Fluent method chaining
- ✅ Predictable behavior

## Available Actions

### Set Flag
```python
Action.set_flag(pending_empty_transition=False)
Action.set_flag(pending_empty_transition=True)
Action.set_flag(pending_empty_transition=False).when("condition")
```

### Update Context
```python
Action.update_context(last_body_detection_time="datetime.now()")
Action.update_context(last_body_detection_time=None)
Action.update_context(last_body_detection_time="datetime.now() if ... else ...")
```

### Cancel Timer
```python
Action.cancel_timer("empty_delay")
Action.cancel_timer(["empty_delay", "inactivity_timeout"])
Action.cancel_timer("empty_delay").when("state == 'OCCUPIED'")
```

### Reset Timer
```python
Action.reset_timer("inactivity_timeout")
Action.reset_timer(["timer1", "timer2"])
Action.reset_timer("timer").when("condition")
```

### Trigger Transition
```python
Action.trigger_transition(
    event={"topic": "delay/empty", "body": 0, "trigger": "immediate_empty"},
    event_class="*Event",
    callback="on_empty_delay_callback"
).when("state == 'OCCUPIED' and pending_empty_transition")
```

### Start/Stop Timer
```python
Action.start_timer("timer_name")
Action.stop_timer("timer_name")
Action.start_timer(["timer1", "timer2"])
```

## Adding Conditions

Use the `.when()` method to add conditions:

```python
Action.set_flag(pending_empty_transition=False)
    .when("not matches_topic('health')")

Action.cancel_timer("empty_delay")
    .when("state == 'OCCUPIED' and pending_empty_transition")
```

## Using the `actions()` Helper

The `actions()` helper function converts action builders to a list of dictionaries:

```python
from action_dsl import Action, actions

actions=actions(
    Action.set_flag(pending_empty_transition=False)
        .when("not matches_topic('health')"),
    Action.cancel_timer("empty_delay"),
    Action.update_context(last_body_detection_time="datetime.now()")
)
```

## Real-World Example

### Complete Transition with Actions

```python
sm.add_transition(
    from_state="EMPTY",
    to_state="OCCUPIED",
    event_class="*Event",
    condition="is_sensor_event('body', 1)",
    description="Body detected - bedroom becomes occupied",
    actions=actions(
        Action.set_flag(pending_empty_transition=False)
            .when("not matches_topic('health')"),
        Action.cancel_timer("empty_delay")
            .when("not matches_topic('health')"),
        Action.update_context(last_body_detection_time="datetime.now()"),
        Action.reset_timer("inactivity_timeout")
            .when("not matches_topic('health')")
    )
)
```

### Event Handler with Actions

```python
sm.add_event_handler(
    event_class="*Event",
    condition="is_sensor_event('body', 0)",
    description="Body sensor no movement (body=0)",
    actions=actions(
        # If already waiting for empty transition, trigger it immediately
        Action.set_flag(pending_empty_transition=False)
            .when("state == 'OCCUPIED' and pending_empty_transition"),
        Action.cancel_timer("empty_delay")
            .when("state == 'OCCUPIED' and pending_empty_transition"),
        Action.trigger_transition(
            event={"topic": "delay/empty", "body": 0, "trigger": "immediate_empty"},
            event_class="*Event",
            callback="on_empty_delay_callback"
        ).when("state == 'OCCUPIED' and pending_empty_transition"),
        # First body=0 event: start delay timer
        Action.set_flag(pending_empty_transition=True)
            .when("state == 'OCCUPIED' and not pending_empty_transition"),
        Action.cancel_timer("inactivity_timeout")
            .when("state == 'OCCUPIED' and not pending_empty_transition"),
        Action.reset_timer("empty_delay")
            .when("state == 'OCCUPIED' and not pending_empty_transition")
    )
)
```

## Backward Compatibility

The Action DSL is **fully backward compatible**:
- Actions are converted to dictionary format internally
- Works with existing state machine builder
- No changes needed to execution engine

## Migration

### Step 1: Import Action DSL
```python
from action_dsl import Action, actions
```

### Step 2: Replace Dictionary Actions
```python
# Old
actions=[{"type": "set_flag", "params": {...}}]

# New
actions=actions(Action.set_flag(...))
```

### Step 3: Add Conditions
```python
# Old
{"condition": "not matches_topic('health')", ...}

# New
.when("not matches_topic('health')")
```

## Summary

The Action DSL provides:
- ✅ **Type-safe** action definitions
- ✅ **Readable** Pythonic syntax
- ✅ **IDE support** with autocomplete
- ✅ **Backward compatible** with existing code
- ✅ **Fluent API** with method chaining

All actions in `main.py` have been converted to use the new Action DSL!

