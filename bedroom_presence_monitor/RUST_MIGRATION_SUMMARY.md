# Rust Migration - Quick Summary

## Overview
Migrate Python `bedroom_presence_monitor` to Rust, creating `bedroom_presence_monitor_rust/` alongside original.

## Project Structure
```
bedroom_presence_monitor_rust/
├── Cargo.toml
├── src/
│   ├── main.rs
│   ├── lib.rs
│   ├── state_machine/  (core state machine)
│   ├── timer_manager.rs
│   ├── mqtt_client.rs
│   ├── ingester.rs
│   ├── dataclasses.rs
│   ├── actions.rs
│   └── helpers.rs
└── tests/
```

## Migration Phases (11 phases, 23 steps)

1. **Project Setup** (30 min) - Create Rust project, configure dependencies
2. **Core Data Structures** (2-3 hrs) - Convert Python classes to Rust structs
3. **Expression Evaluation** (3-4 hrs) - Implement condition evaluation
4. **Timer Management** (2-3 hrs) - Timer system with async
5. **Action System** (2-3 hrs) - Action execution and context
6. **Payload Ingestion** (2-3 hrs) - MQTT message parsing
7. **MQTT Integration** (2-3 hrs) - MQTT client and event loop
8. **State Machine Config** (3-4 hrs) - Bedroom presence configuration
9. **Main Application** (2-3 hrs) - CLI and event loop
10. **Testing** (3-4 hrs) - Unit and integration tests
11. **Documentation** (1-2 hrs) - README and polish

**Total Time:** 23-33 hours (3-4 days)

## Key Dependencies
- `rumqttc` or `paho-mqtt` - MQTT client
- `tokio` - Async runtime
- `serde` + `serde_json` - JSON serialization
- `chrono` - Date/time
- `anyhow` + `thiserror` - Error handling
- `clap` - CLI parsing
- `tracing` - Logging

## Expected Results
- **Memory:** 2-5 MB RSS (78-91% reduction from 23 MB)
- **Performance:** 10-100x faster CPU operations
- **Startup:** 0.01-0.05s (vs 0.5-1s Python)

## Design Decisions
1. **Expression Evaluation:** Simple string matching (can upgrade later)
2. **Async:** `tokio` for async/await
3. **Errors:** `anyhow` + `thiserror`
4. **History:** Bounded (50 transitions, 100 messages)
5. **Timers:** `tokio::time` with async

## Validation Points
11 validation points throughout migration to ensure correctness.

## Next Step
Review `RUST_MIGRATION_PLAN.md` for detailed plan and approve before execution.
