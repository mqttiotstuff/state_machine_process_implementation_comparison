# State Machine DSL Analysis & Design

## Current Approach Analysis

### Current State
- **Configuration Format**: Dictionary-based JSON-like structure
- **Expression Evaluation**: String expressions evaluated with `eval()` at runtime
- **Performance**: Expressions parsed and evaluated on every message
- **Type Safety**: None - all runtime checks
- **IDE Support**: Limited (no autocomplete, no type hints)

### Issues with Current Approach

1. **Performance**: `eval()` is slow - parses and compiles Python code every time
2. **Security**: `eval()` can be risky (though we limit builtins)
3. **Debugging**: Hard to debug - errors occur at runtime
4. **Type Safety**: No compile-time validation
5. **IDE Support**: No autocomplete, no refactoring support
6. **Maintainability**: String expressions are hard to maintain

## Proposed DSL Design

### Goals
1. **Pythonic**: Use Python's native syntax
2. **Type-Safe**: Leverage Python's type system
3. **Compiled**: Pre-compile expressions to bytecode
4. **Fast**: Execute compiled functions instead of `eval()`
5. **IDE-Friendly**: Full autocomplete and type checking
6. **Backward Compatible**: Can still use dict-based config

### DSL Structure

```python
from statemachine_dsl import StateMachine, State, Transition, Timer, EventHandler
from statemachine_dsl.helpers import is_sensor_event, get_sensor_value, matches_topic, is_timer

# Define state machine using Python DSL
bedroom_monitor = StateMachine(
    name="bedroom_presence_monitor",
    main_topic="home/esp04",
    states=[
        State("EMPTY", description="Bedroom is empty", initial=True),
        State("OCCUPIED", description="Bedroom is occupied"),
        State("UNKNOWN", description="Device health issue"),
    ],
    transitions=[
        Transition(
            from_state="EMPTY",
            to_state="OCCUPIED",
            event_class="*Event",
            condition=lambda event, topic, instance: is_sensor_event(instance, 'body', 1, topic),
            description="Body detected"
        ),
        # ... more transitions
    ],
    timers=[
        Timer(
            name="inactivity_timeout",
            state="OCCUPIED",
            duration_seconds=30,
            trigger_transition="OCCUPIED->EMPTY",
            description="Inactivity timeout"
        )
    ]
)
```

### Expression Compilation

Instead of string expressions, we compile them to optimized callables:

```python
# String expression (current)
condition = "is_sensor_event('body', 1)"

# Compiled expression (proposed)
condition = compile_expression(
    "is_sensor_event('body', 1)",
    context_vars=['event', 'topic', 'instance', 'state'],
    helper_functions={
        'is_sensor_event': lambda instance, sensor, val, topic: ...,
        'get_sensor_value': lambda instance, sensor, topic: ...,
        # ...
    }
)
# Returns: Callable[[Dict[str, Any]], bool]
```

## Implementation Plan

### Phase 1: Expression Compiler
- Create `ExpressionCompiler` class
- Compile string expressions to Python bytecode
- Cache compiled expressions
- Support helper function injection

### Phase 2: DSL Builder
- Create fluent Python API
- Support both DSL and dict-based config
- Type hints for IDE support

### Phase 3: Performance Optimization
- Bytecode caching
- Expression optimization
- Lazy evaluation where possible

### Phase 4: Migration Tools
- Convert dict-based config to DSL
- Validate compiled expressions
- Performance benchmarks

## Benefits

1. **Performance**: 10-100x faster (compiled vs eval)
2. **Type Safety**: Catch errors at definition time
3. **IDE Support**: Full autocomplete and refactoring
4. **Debugging**: Better error messages and stack traces
5. **Maintainability**: Python code is easier to maintain than strings
6. **Testing**: Can unit test expressions directly

## Backward Compatibility

The DSL will support both approaches:
- New code: Use DSL
- Existing code: Continue using dict-based config
- Migration: Automatic conversion tools

