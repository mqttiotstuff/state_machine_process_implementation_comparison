# Generic Context System Refactoring

## Summary

Removed business-specific variables (`min_healthy_memory_bytes`, `last_body_detection_time`) from the generic `StateMachineEngine` implementation and moved them to a declarative context system.

## Changes Made

### 1. StateMachineEngine - Made Generic

**Removed:**
- `MIN_HEALTHY_MEMORY_BYTES` class constant
- `min_healthy_memory_bytes` instance variable
- `last_body_detection_time` instance variable
- `pending_empty_transition` instance variable (now in context)

**Added:**
- Generic `self.context: Dict[str, Any]` dictionary
- Context initialized from `state_machine.context_variables`

**Updated Methods:**
- `_is_health_unhealthy()`: Now uses `self.context.get('min_healthy_memory_bytes')` instead of hardcoded threshold
- `_get_timer_context()`: Returns `**self.context` instead of hardcoded variables
- `_get_action_context()`: Returns `**self.context` instead of hardcoded variables
- `_execute_actions()`: Updates `self.context[key]` generically instead of hardcoded variable assignments
- `reset()`: Resets context from `state_machine.context_variables`
- `get_inactivity_info()`: Uses `self.context.get('last_body_detection_time')` instead of instance variable

### 2. StateMachine - Added Context Variables

**Added:**
- `context_variables: Dict[str, Any]` field to store business-specific configuration

### 3. StateMachineDSL - Support Context Variables

**Updated:**
- `__init__()`: Added `context_variables` parameter
- `to_dict()`: Includes `context_variables` in output
- `create_state_machine()`: Added `context_variables` parameter

### 4. StateMachineBuilder - Support Context Variables

**Updated:**
- `build_state_machine()`: Added `context_variables` parameter
- `create_state_machine_from_dict()`: Extracts and sets `context_variables` from config

### 5. main.py - Define Context Variables

**Updated:**
- `build_state_machine_with_dsl()`: Defines context variables:
  ```python
  context_variables = {
      "min_healthy_memory_bytes": 2000,  # 2KB minimum
      "pending_empty_transition": False,
      "last_body_detection_time": None,
  }
  ```
- Removed `min_healthy_memory_bytes` parameter from `StateMachineEngine` initialization
- Updated reference to `engine.pending_empty_transition` to `engine.context.get('pending_empty_transition', False)`

## Benefits

1. **Generic Engine**: `StateMachineEngine` is now completely generic with no business-specific logic
2. **Declarative Configuration**: Business-specific variables are defined in the state machine configuration
3. **Reusability**: The same engine can be used for different state machines with different context variables
4. **Flexibility**: Context variables can be easily added/removed without modifying the engine
5. **DRY Principle**: No duplication of business logic in the engine

## Context Variables Usage

Context variables are:
- **Defined** in the state machine configuration (DSL or dict)
- **Initialized** in `StateMachineEngine.__init__()` from `state_machine.context_variables`
- **Accessed** via `self.context[key]` in the engine
- **Updated** via `update_context` actions in transitions/event handlers
- **Reset** to initial values in `reset()` method

## Example

```python
# Define context variables in DSL
sm = create_state_machine(
    name="bedroom_monitor",
    main_topic="home/esp04",
    context_variables={
        "min_healthy_memory_bytes": 2000,
        "pending_empty_transition": False,
        "last_body_detection_time": None
    }
)

# Access in conditions/actions
# Conditions can use: context.get('min_healthy_memory_bytes')
# Actions can update: Action.update_context(last_body_detection_time="datetime.now()")
```

## Migration Notes

- All business-specific variables must now be defined in `context_variables`
- References to `engine.min_healthy_memory_bytes` should use `engine.context.get('min_healthy_memory_bytes')`
- References to `engine.last_body_detection_time` should use `engine.context.get('last_body_detection_time')`
- References to `engine.pending_empty_transition` should use `engine.context.get('pending_empty_transition', False)`

## Testing

All tests pass:
- ✓ Context initialization from state machine
- ✓ Health unhealthy check using context threshold
- ✓ Context updates via actions
- ✓ Timer context includes all context variables
- ✓ DSL integration with context variables
- ✓ State machine builder with context variables

