# Testing Guide

This document describes how to run tests for the bedroom_presence_monitor Rust implementation.

## Running Tests

### Run All Tests
```bash
cargo test
```

### Run Only Library Tests
```bash
cargo test --lib
```

### Run Only Integration Tests
```bash
cargo test --test integration_tests
```

### Run Tests for a Specific Module
```bash
# Test helpers module
cargo test --lib helpers

# Test state machine
cargo test --lib state_machine

# Test timer manager
cargo test --lib timer_manager

# Test ingester
cargo test --lib ingester
```

### Run a Specific Test
```bash
cargo test test_is_sensor_event_body
```

### Run Tests with Output
```bash
cargo test -- --nocapture
```

### Run Tests in Parallel (default)
```bash
cargo test
```

### Run Tests Sequentially
```bash
cargo test -- --test-threads=1
```

## Test Organization

### Unit Tests
Located in each module's `tests.rs` file:
- `src/lib_state_machine/helpers/tests.rs` - Helper function tests
- `src/lib_state_machine/state_machine/tests.rs` - State machine core tests
- `src/lib_state_machine/timer_manager/tests.rs` - Timer manager tests
- `src/ingester/tests.rs` - Payload ingester tests

### Integration Tests
Located in `tests/integration_tests.rs`:
- End-to-end state machine transitions
- Ingester integration
- Timer manager integration

## Test Coverage

### Helper Functions (`helpers/tests.rs`)
- ✅ `test_is_sensor_event_body` - Body sensor event detection
- ✅ `test_is_sensor_event_health` - Health sensor event detection
- ✅ `test_get_sensor_value` - Sensor value extraction
- ✅ `test_matches_topic` - Topic pattern matching
- ✅ `test_is_timer` - Timer trigger matching
- ✅ `test_is_health_unhealthy` - Health threshold checking
- ✅ `test_evaluate_condition_simple` - Simple condition evaluation
- ✅ `test_evaluate_condition_with_state` - State-based conditions
- ✅ `test_evaluate_condition_boolean_logic` - Boolean logic (AND, OR, NOT)

### State Machine (`state_machine/tests.rs`)
- ✅ `test_state_machine_creation` - Basic state machine creation
- ✅ `test_state_machine_validation_no_states` - Validation: no states
- ✅ `test_state_machine_validation_no_initial` - Validation: no initial state
- ✅ `test_state_machine_validation_multiple_initial` - Validation: multiple initial states
- ✅ `test_transition_matching` - Transition matching with conditions
- ✅ `test_transition_no_match` - No transition when condition fails
- ✅ `test_state_history_bounded` - History bounding (max 50 entries)

### Timer Manager (`timer_manager/tests.rs`)
- ✅ `test_timer_start_stop` - Start and stop timers
- ✅ `test_timer_reset` - Reset timer functionality
- ✅ `test_timer_cancel_all` - Cancel all active timers

### Ingester (`ingester/tests.rs`)
- ✅ `test_ingest_body_event` - Body sensor event ingestion
- ✅ `test_ingest_health_state` - Health sensor state ingestion
- ✅ `test_ingest_json_payload` - JSON payload parsing
- ✅ `test_ingest_unknown_topic` - Error handling for unknown topics

### Integration Tests (`tests/integration_tests.rs`)
- ✅ `test_state_machine_transitions` - Full transition flow
- ✅ `test_ingester_body_event` - Ingester + state machine
- ✅ `test_ingester_health_state` - Health state processing
- ✅ `test_timer_manager_basic` - Timer manager integration

## Quick Test Commands

```bash
# Quick smoke test
cargo test --lib -- --nocapture test_state_machine_creation

# Test expression evaluation
cargo test --lib helpers::tests

# Test all state machine functionality
cargo test --lib state_machine::tests

# Test timer functionality
cargo test --lib timer_manager::tests

# Run all tests with output
cargo test -- --nocapture

# Run tests and show test names
cargo test -- --list
```

## Debugging Tests

### Run with Backtrace
```bash
RUST_BACKTRACE=1 cargo test
```

### Run Single Test with Output
```bash
cargo test test_name -- --nocapture
```

### Run Tests with Logging
```bash
RUST_LOG=debug cargo test -- --nocapture
```

## Continuous Testing

For rapid development, use `cargo watch`:

```bash
# Install cargo-watch if not already installed
cargo install cargo-watch

# Watch and run tests on file changes
cargo watch -x test
```

## Test Best Practices

1. **Unit Tests**: Test individual functions and methods in isolation
2. **Integration Tests**: Test component interactions
3. **Async Tests**: Use `#[tokio::test]` for async functions
4. **Test Data**: Use `serde_json::json!` macro for test data
5. **Assertions**: Use descriptive assertion messages

## Adding New Tests

When adding new functionality, add corresponding tests:

1. Add unit tests in the module's `tests.rs` file
2. Add integration tests in `tests/integration_tests.rs`
3. Run tests to ensure they pass
4. Update this document with new test descriptions

---

*For more information, see Rust testing documentation: https://doc.rust-lang.org/book/ch11-00-testing.html*

