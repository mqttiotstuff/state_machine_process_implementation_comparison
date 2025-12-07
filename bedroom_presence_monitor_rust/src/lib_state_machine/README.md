# lib_state_machine - Generic State Machine Library (Rust)

This library provides a complete, generic state machine implementation that can be used for any state machine-based system. All components are business-logic-free and reusable.

## Structure

```
lib_state_machine/
├── mod.rs              # Main exports
├── state_machine/      # Core state machine classes
│   ├── mod.rs
│   ├── state.rs        # State definition
│   ├── transition.rs   # Transition definition
│   ├── timer.rs        # Timer definition
│   ├── event_handler.rs # Event handler definition
│   └── engine.rs       # State machine engine
├── timer_manager.rs    # Generic timer management system
├── helpers.rs          # Helper functions and expression evaluation
└── actions.rs          # Action system
```

## Key Features

- **Generic**: No business-specific logic
- **Configurable**: All behavior defined through state machine configuration
- **Expression Evaluation**: Uses Rhai scripting engine for flexible condition evaluation
- **Type-safe**: Compile-time guarantees
- **Async**: Built on Tokio for efficient I/O
- **Timer System**: Generic timer management with conditions
- **Context Variables**: Configurable context for business-specific data

## Expression Evaluation

The library uses **Rhai** (a Rust scripting engine) for evaluating conditions. This provides:

- **Flexible**: Supports complex boolean expressions
- **Safe**: Sandboxed execution
- **Fast**: Compiled expressions
- **Python-like**: Supports Python-like syntax (transformed to Rhai)

### Supported Syntax

- Helper functions: `is_sensor_event('body', 1)`, `get_sensor_value('body')`, etc.
- Boolean logic: `and`, `or`, `not` (transformed to `&&`, `||`, `!`)
- Comparisons: `==`, `!=`, `is None` (transformed to `== ()`)
- Context variables: Direct access to context variables

## Usage

```rust
use bedroom_presence_monitor::lib_state_machine::*;

// Create state machine
let mut sm = StateMachine::new("my_sm".to_string(), "home/device".to_string());

// Add states
sm.add_state(State::new("STATE1".to_string(), None, true));

// Add transitions
sm.add_transition(Transition::new(
    "STATE1".to_string(),
    "STATE2".to_string(),
    "*Event".to_string(),
    Some("is_sensor_event('body', 1)".to_string()),
));

// Validate
sm.validate()?;

// Process events
let result = sm.process_event(event_instance, "SensorsBodyEvent", "home/device/sensors/body")?;
```

## Comparison with Python Version

| Feature | Python | Rust |
|---------|--------|------|
| Expression Evaluation | `eval()` | Rhai engine |
| Memory | 23 MB | 2-5 MB |
| Performance | Baseline | 10-100x faster |
| Type Safety | Runtime | Compile-time |

---

*Part of bedroom_presence_monitor Rust implementation*

