# lib_state_machine - Generic State Machine Library

This library provides a complete, generic state machine implementation that can be used for any state machine-based system. All components are business-logic-free and reusable.

## Structure

```
lib_state_machine/
├── __init__.py              # Main exports
├── state_machine.py         # Core state machine classes (State, Transition, Timer, etc.)
├── state_machine_engine.py  # State machine engine that processes messages
├── timer_manager.py         # Generic timer management system
├── state_machine_builder.py # Builder for creating state machines from config
├── statemachine_dsl.py      # Python DSL for defining state machines
├── expression_compiler.py   # Expression compilation for performance
├── enhanced_compilation.py  # Enhanced compilation system
├── action_context.py        # Action validation and context
├── action_dsl.py            # Python DSL for actions
└── compiled_state_machine.py # Compiled state machine support
```

## Usage

```python
from lib_state_machine import (
    StateMachineEngine,
    create_state_machine,
    compile_state_machine,
    compile_all_expressions,
    Action,
    actions,
)

# Create state machine using DSL
sm = create_state_machine(
    name="my_state_machine",
    main_topic="home/device",
    context_variables={"threshold": 100}
)

# Add states, transitions, timers, etc.
sm.add_state("STATE1", initial=True)
sm.add_state("STATE2")

# Create engine
engine = StateMachineEngine(sm, ingester)
```

## Key Features

- **Generic**: No business-specific logic
- **Configurable**: All behavior defined through state machine configuration
- **Compiled**: Expression compilation for 5x performance improvement
- **Type-safe**: Action validation at compile time
- **DSL Support**: Fluent Python API for defining state machines
- **Timer System**: Generic timer management with conditions
- **Context Variables**: Configurable context for business-specific data

## Exports

### Core Classes
- `StateMachine` - Main state machine class
- `State` - State definition
- `Transition` - Transition definition
- `Timer` - Timer configuration
- `Action` - Action definition
- `EventHandler` - Event handler definition

### Engine
- `StateMachineEngine` - Processes messages and maintains state
- `TimerManager` - Manages timers

### Builders
- `build_state_machine()` - Build from definitions
- `create_state_machine_from_dict()` - Build from dictionary
- `create_state_machine()` - DSL builder

### Compilation
- `compile_state_machine()` - Compile transition conditions
- `compile_all_expressions()` - Compile all expressions
- `ExpressionCompiler` - Expression compiler

### Actions
- `Action` - Action DSL
- `actions()` - Action list builder
- `ActionContext` - Action validation
- `validate_state_machine_actions()` - Validate all actions

### Exceptions
- `StateMachineError` - Base exception
- `InvalidStateError` - Invalid state error
- `InvalidTransitionError` - Invalid transition error

