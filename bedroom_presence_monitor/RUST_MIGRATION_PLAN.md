# Rust Migration Plan - bedroom_presence_monitor

## Overview

This document outlines the step-by-step plan to migrate the Python `bedroom_presence_monitor` to Rust, creating a new project `bedroom_presence_monitor_rust` alongside the original.

## Project Structure

```
bedroom_presence_monitor_rust/
├── Cargo.toml                          # Rust project configuration
├── README.md                            # Project documentation
├── src/
│   ├── main.rs                          # Application entry point
│   ├── lib.rs                           # Library root
│   ├── state_machine/                   # State machine core
│   │   ├── mod.rs
│   │   ├── state.rs                     # State definition
│   │   ├── transition.rs                # Transition definition
│   │   ├── timer.rs                     # Timer definition
│   │   ├── event_handler.rs             # Event handler
│   │   └── engine.rs                    # State machine engine
│   ├── timer_manager.rs                 # Timer management
│   ├── mqtt_client.rs                   # MQTT client wrapper
│   ├── ingester.rs                      # Payload ingester
│   ├── dataclasses.rs                   # Event/State structures
│   ├── actions.rs                       # Action system
│   └── helpers.rs                       # Helper functions
└── tests/
    └── integration_tests.rs             # Integration tests
```

## Migration Steps

### Phase 1: Project Setup (Step 1-2)
**Estimated Time:** 30 minutes

#### Step 1: Create Rust Project Structure
- [ ] Create `bedroom_presence_monitor_rust/` directory
- [ ] Initialize Cargo project: `cargo init --name bedroom_presence_monitor`
- [ ] Configure `Cargo.toml` with dependencies:
  - `rumqttc` or `paho-mqtt` (MQTT client)
  - `serde` + `serde_json` (JSON serialization)
  - `tokio` (async runtime)
  - `chrono` (datetime handling)
  - `anyhow` (error handling)
  - `thiserror` (custom errors)

#### Step 2: Create Module Structure
- [ ] Create module files in `src/`
- [ ] Set up `lib.rs` with module declarations
- [ ] Create basic README.md

**Validation Point 1:** ✅ Project structure created, `cargo build` succeeds

---

### Phase 2: Core Data Structures (Step 3-5)
**Estimated Time:** 2-3 hours

#### Step 3: Implement Dataclasses (Rust Structs)
- [ ] Convert `HomeEsp04State` → `HomeEsp04State` struct
- [ ] Convert `SensorsBodyEvent` → `SensorsBodyEvent` struct
- [ ] Add `serde` derives for JSON serialization
- [ ] Implement validation methods

**Files:**
- `src/dataclasses.rs`

**Python Reference:**
- `home_esp04/dataclasses.py`

#### Step 4: Implement Core State Machine Types
- [ ] `State` struct (name, description, initial flag)
- [ ] `Transition` struct (from_state, to_state, event_class, condition)
- [ ] `Timer` struct (name, state, duration, trigger_transition)
- [ ] `EventHandler` struct (event_class, condition, actions)
- [ ] `Action` enum (SetFlag, UpdateContext, ResetTimer, etc.)

**Files:**
- `src/state_machine/state.rs`
- `src/state_machine/transition.rs`
- `src/state_machine/timer.rs`
- `src/state_machine/event_handler.rs`
- `src/actions.rs`

**Python Reference:**
- `lib_state_machine/state_machine.py`

#### Step 5: Implement State Machine Core
- [ ] `StateMachine` struct with states, transitions, timers, event_handlers
- [ ] Context variables (HashMap<String, Value>)
- [ ] Current state tracking
- [ ] State history (bounded Vec)
- [ ] Validation methods

**Files:**
- `src/state_machine/mod.rs`
- `src/state_machine/engine.rs`

**Python Reference:**
- `lib_state_machine/state_machine.py`

**Validation Point 2:** ✅ Core types compile, basic state machine can be created

---

### Phase 3: Expression Evaluation (Step 6-7)
**Estimated Time:** 3-4 hours

#### Step 6: Implement Helper Functions
- [ ] `is_sensor_event(instance, sensor, value, topic) -> bool`
- [ ] `get_sensor_value(instance, sensor, topic) -> Option<i32>`
- [ ] `matches_topic(pattern, topic) -> bool`
- [ ] `is_timer(trigger, ...) -> bool`
- [ ] `is_health_unhealthy(instance, min_bytes) -> bool`

**Files:**
- `src/helpers.rs`

**Python Reference:**
- `main.py` - `create_helper_functions()`

#### Step 7: Implement Condition Evaluation
- [ ] Simple condition evaluator (no Python `eval()`)
- [ ] Parse condition strings into AST or use match expressions
- [ ] Evaluate conditions with context (instance, topic, state, context_vars)
- [ ] Support for helper function calls

**Approach Options:**
1. **Simple:** Hardcode condition matching (match on condition strings)
2. **Medium:** Use `pest` or `nom` for parsing condition expressions
3. **Advanced:** Use `rhai` scripting engine (similar to Python eval)

**Recommendation:** Start with Option 1 (simple matching), upgrade if needed

**Files:**
- `src/state_machine/transition.rs` - `matches_event()` method
- `src/helpers.rs` - condition evaluation

**Python Reference:**
- `lib_state_machine/state_machine.py` - `Transition.matches_event()`

**Validation Point 3:** ✅ Conditions can be evaluated, transitions match correctly

---

### Phase 4: Timer Management (Step 8-9)
**Estimated Time:** 2-3 hours

#### Step 8: Implement Timer Manager
- [ ] `TimerManager` struct
- [ ] Timer storage (HashMap<String, TimerState>)
- [ ] Start/stop/reset/cancel timer methods
- [ ] Timer state tracking (active, elapsed, remaining)
- [ ] Thread-safe timer operations (use `Arc<Mutex<>>` or `tokio::sync::Mutex`)

**Files:**
- `src/timer_manager.rs`

**Python Reference:**
- `lib_state_machine/timer_manager.py`

#### Step 9: Integrate Timer with State Machine
- [ ] Timer callbacks on state change
- [ ] Timer-triggered transitions
- [ ] Timer condition evaluation
- [ ] Async timer handling with `tokio::time`

**Files:**
- `src/state_machine/engine.rs`
- `src/timer_manager.rs`

**Python Reference:**
- `lib_state_machine/state_machine_engine.py` - TimerManager integration

**Validation Point 4:** ✅ Timers start/stop correctly, trigger transitions

---

### Phase 5: Action System (Step 10-11)
**Estimated Time:** 2-3 hours

#### Step 10: Implement Action Execution
- [ ] `Action` enum with variants:
  - `SetFlag { name: String, value: bool }`
  - `UpdateContext { key: String, value: Value }`
  - `ResetTimer { name: String }`
  - `CancelTimer { name: String }`
  - `TriggerTransition { ... }`
- [ ] Action condition evaluation
- [ ] Action execution with context updates

**Files:**
- `src/actions.rs`
- `src/state_machine/engine.rs`

**Python Reference:**
- `lib_state_machine/state_machine_engine.py` - `_execute_actions()`
- `lib_state_machine/action_dsl.py`

#### Step 11: Implement Action Context
- [ ] Context variable updates
- [ ] Flag management
- [ ] Timer operations from actions
- [ ] State-dependent action execution

**Files:**
- `src/state_machine/engine.rs`

**Python Reference:**
- `lib_state_machine/state_machine_engine.py` - `_execute_actions()`

**Validation Point 5:** ✅ Actions execute correctly, context updates work

---

### Phase 6: Payload Ingestion (Step 12-13)
**Estimated Time:** 2-3 hours

#### Step 12: Implement Payload Ingester
- [ ] `HomeEsp04PayloadIngester` struct
- [ ] Topic schema mapping
- [ ] JSON payload parsing
- [ ] Event/State instance creation
- [ ] Type validation and conversion

**Files:**
- `src/ingester.rs`

**Python Reference:**
- `home_esp04/ingester.py`

#### Step 13: Integrate Ingester with Engine
- [ ] Process MQTT messages through ingester
- [ ] Create typed event/state instances
- [ ] Pass to state machine engine
- [ ] Handle ingestion errors

**Files:**
- `src/state_machine/engine.rs`
- `src/main.rs`

**Python Reference:**
- `lib_state_machine/state_machine_engine.py` - `process_message()`

**Validation Point 6:** ✅ Messages ingested correctly, events created

---

### Phase 7: MQTT Integration (Step 14-15)
**Estimated Time:** 2-3 hours

#### Step 14: Implement MQTT Client
- [ ] MQTT client wrapper using `rumqttc` or `paho-mqtt`
- [ ] Connection management (connect, disconnect, reconnect)
- [ ] Topic subscription
- [ ] Message publishing
- [ ] Async message handling with `tokio`

**Files:**
- `src/mqtt_client.rs`

**Python Reference:**
- `main.py` - `StateMachineMQTTClient`

#### Step 15: Integrate MQTT with State Machine
- [ ] Subscribe to topics (`home/esp04/sensors/+`)
- [ ] Process incoming messages
- [ ] Publish state changes to `analysis/bedroom_presence_monitor`
- [ ] Handle connection errors and reconnection

**Files:**
- `src/main.rs`
- `src/mqtt_client.rs`

**Python Reference:**
- `main.py` - `StateMachineMQTTClient.on_message()`

**Validation Point 7:** ✅ MQTT connection works, messages received and processed

---

### Phase 8: State Machine Configuration (Step 16-17)
**Estimated Time:** 3-4 hours

#### Step 16: Implement State Machine Builder
- [ ] Builder pattern for state machine creation
- [ ] Add states, transitions, timers, event handlers
- [ ] Context variables configuration
- [ ] Validation of state machine definition

**Files:**
- `src/state_machine/builder.rs`

**Python Reference:**
- `main.py` - `build_state_machine_with_dsl()`
- `lib_state_machine/statemachine_dsl.py`

#### Step 17: Configure Bedroom Presence Monitor
- [ ] Define states: EMPTY, OCCUPIED, UNKNOWN
- [ ] Define transitions (6 transitions)
- [ ] Define timers (inactivity_timeout, empty_delay)
- [ ] Define event handlers (body=1, body=0)
- [ ] Set context variables (min_healthy_memory_bytes, etc.)

**Files:**
- `src/main.rs` - `build_state_machine()`

**Python Reference:**
- `main.py` - `build_state_machine_with_dsl()` (lines 280-447)

**Validation Point 8:** ✅ State machine configured correctly, matches Python behavior

---

### Phase 9: Main Application (Step 18-19)
**Estimated Time:** 2-3 hours

#### Step 18: Implement Main Application Logic
- [ ] Command-line argument parsing (`clap`)
- [ ] State machine initialization
- [ ] MQTT client initialization
- [ ] Event loop (tokio runtime)
- [ ] Error handling and logging

**Files:**
- `src/main.rs`

**Python Reference:**
- `main.py` - `main()` function

#### Step 19: Add Logging and Monitoring
- [ ] Structured logging (`tracing` or `log`)
- [ ] State change logging
- [ ] Message processing logs
- [ ] Error reporting

**Files:**
- `src/main.rs`
- `src/state_machine/engine.rs`

**Python Reference:**
- `main.py` - print statements

**Validation Point 9:** ✅ Application runs, processes messages, logs correctly

---

### Phase 10: Testing & Validation (Step 20-21)
**Estimated Time:** 3-4 hours

#### Step 20: Unit Tests
- [ ] State machine core tests
- [ ] Transition matching tests
- [ ] Timer tests
- [ ] Action execution tests
- [ ] Ingester tests

**Files:**
- `src/state_machine/*.rs` - `#[cfg(test)]` modules
- `tests/integration_tests.rs`

#### Step 21: Integration Testing
- [ ] End-to-end message processing
- [ ] State transition verification
- [ ] Timer behavior verification
- [ ] MQTT integration tests
- [ ] Compare behavior with Python version

**Files:**
- `tests/integration_tests.rs`

**Validation Point 10:** ✅ All tests pass, behavior matches Python version

---

### Phase 11: Documentation & Polish (Step 22-23)
**Estimated Time:** 1-2 hours

#### Step 22: Documentation
- [ ] README.md with usage instructions
- [ ] Code documentation (rustdoc)
- [ ] Architecture overview
- [ ] Migration notes

**Files:**
- `README.md`
- Code comments

#### Step 23: Build & Deployment
- [ ] Optimize build (`--release`)
- [ ] Create run script
- [ ] Memory profiling
- [ ] Performance comparison

**Files:**
- `run.sh`
- `README.md`

**Validation Point 11:** ✅ Documentation complete, ready for production

---

## Key Design Decisions

### 1. Expression Evaluation Strategy

**Option A: Simple String Matching (Recommended for MVP)**
- Match condition strings directly
- Fast, no parsing overhead
- Limited flexibility

**Option B: Expression Parser**
- Use `pest` or `nom` to parse conditions
- More flexible
- More complex

**Option C: Scripting Engine**
- Use `rhai` for dynamic evaluation
- Most flexible (closest to Python)
- Runtime overhead

**Decision:** Start with Option A, upgrade if needed

### 2. Async Runtime

**Decision:** Use `tokio` for async/await
- MQTT client is async
- Timer management benefits from async
- Modern Rust standard

### 3. Error Handling

**Decision:** Use `anyhow` for application errors, `thiserror` for library errors
- Better error messages
- Easy error propagation
- Type-safe error handling

### 4. State Machine History

**Decision:** Bounded Vec (max 50 transitions, 100 messages)
- Prevents unbounded growth
- Matches Python optimization
- Still provides debugging info

### 5. Timer Implementation

**Decision:** Use `tokio::time` with `tokio::spawn` for timers
- Native async support
- Efficient resource usage
- Easy cancellation

---

## Dependencies

```toml
[dependencies]
# MQTT
rumqttc = "0.21"  # or paho-mqtt = "0.12"

# Async runtime
tokio = { version = "1.35", features = ["full"] }

# Serialization
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"

# Date/time
chrono = { version = "0.4", features = ["serde"] }

# Error handling
anyhow = "1.0"
thiserror = "1.0"

# CLI
clap = { version = "4.4", features = ["derive"] }

# Logging
tracing = "0.1"
tracing-subscriber = "0.3"

# Optional: Expression evaluation
# rhai = "1.19"  # If using scripting engine
# pest = "2.7"   # If using parser
```

---

## Expected Results

### Memory Usage
- **Current Python:** 23 MB RSS
- **Target Rust:** 2-5 MB RSS (78-91% reduction)

### Performance
- **Message Processing:** 10-50x faster
- **Expression Evaluation:** 50-100x faster (no eval overhead)
- **Startup Time:** 0.01-0.05s (vs 0.5-1s Python)

### Binary Size
- **Release Binary:** 2-5 MB (statically linked)
- **Dependencies:** Included in binary

---

## Validation Checklist

Before proceeding with each phase, validate:

- [ ] Previous phase completed and tested
- [ ] Code compiles without errors
- [ ] Basic functionality works
- [ ] Tests pass (if applicable)
- [ ] Documentation updated

---

## Timeline Estimate

| Phase | Steps | Time | Cumulative |
|-------|-------|------|------------|
| Phase 1 | 1-2 | 30 min | 30 min |
| Phase 2 | 3-5 | 2-3 hrs | 3-3.5 hrs |
| Phase 3 | 6-7 | 3-4 hrs | 6-7.5 hrs |
| Phase 4 | 8-9 | 2-3 hrs | 8-10.5 hrs |
| Phase 5 | 10-11 | 2-3 hrs | 10-13.5 hrs |
| Phase 6 | 12-13 | 2-3 hrs | 12-16.5 hrs |
| Phase 7 | 14-15 | 2-3 hrs | 14-19.5 hrs |
| Phase 8 | 16-17 | 3-4 hrs | 17-23.5 hrs |
| Phase 9 | 18-19 | 2-3 hrs | 19-26.5 hrs |
| Phase 10 | 20-21 | 3-4 hrs | 22-30.5 hrs |
| Phase 11 | 22-23 | 1-2 hrs | 23-32.5 hrs |

**Total Estimated Time:** 23-33 hours (3-4 days of focused work)

---

## Next Steps

1. **Review this plan** - Validate approach and design decisions
2. **Approve or modify** - Adjust based on feedback
3. **Begin Phase 1** - Start with project setup
4. **Iterate** - Complete each phase with validation

---

## Questions for Validation

1. **Expression Evaluation:** Simple matching (Option A) or parser/scripting (B/C)?
2. **MQTT Library:** `rumqttc` or `paho-mqtt`? (rumqttc is more Rust-native)
3. **Async Runtime:** Confirm `tokio` is acceptable?
4. **Error Handling:** `anyhow` + `thiserror` approach OK?
5. **Testing Strategy:** Unit tests + integration tests sufficient?

---

*Ready for validation and approval before execution*

