# Lua Implementation Notes

## Implementation Status

✅ **Completed:**
- Generic state machine core (`lib_state_machine/state_machine.lua`)
- State machine engine (`lib_state_machine/state_machine_engine.lua`)
- Timer manager (`lib_state_machine/timer_manager.lua`)
- Helper functions (`lib_state_machine/helpers.lua`)
- Bedroom-specific ingester (`home_esp04/ingester.lua`)
- State machine configuration (`bedroom_presence_monitor.lua`)
- Main entry point (`main.lua`)
- README and setup script

⚠️ **Needs Testing/Adjustment:**
- MQTT library integration (API may vary by library)
- Timer check loop (coroutine vs thread)
- Condition evaluation (may need more robust evaluator)
- Error handling and edge cases

## Key Differences from Python

### 1. Module System
- Lua uses `require()` instead of `import`
- Module paths use dots: `lib_state_machine.state_machine`
- No `__init__.py` equivalent - each file is a module

### 2. Object-Oriented Programming
- Lua uses metatables for OOP
- `obj:method()` syntax for method calls
- `self` is implicit in method definitions

### 3. Condition Evaluation
- Python uses `eval()` with full Python syntax
- Lua uses `load()` which is more limited
- May need a more sophisticated expression evaluator for complex conditions

### 4. MQTT Library
- Python uses `paho-mqtt` (mature, well-documented)
- Lua has multiple options: `mqtt`, `lua-mqtt`, `mosquitto` bindings
- API may differ - adjust `main.lua` accordingly

### 5. Timer Management
- Python uses `threading.Timer`
- Lua uses `socket.gettime()` with periodic checking
- Timer check loop runs every 100ms

## Potential Improvements

### 1. Expression Evaluator
Consider using a more robust expression evaluator:
- `lua-expr` - Lua expression evaluator
- Custom evaluator for Python-like syntax

### 2. MQTT Library
Research and test different MQTT libraries:
- `mqtt` - Pure Lua implementation
- `lua-mqtt` - Alternative implementation
- `mosquitto` - C bindings (more efficient)

### 3. Async/Timer Handling
- Consider using `lua-ev` or similar for event loop
- Or use coroutines more extensively
- Or use separate thread for timer checking

### 4. Error Handling
- Add more robust error handling
- Better error messages
- Graceful degradation

### 5. Testing
- Unit tests for state machine
- Integration tests with MQTT broker
- Performance tests

## Known Issues

1. **Condition Evaluation**: Simple `load()` may not handle all Python-like expressions
2. **MQTT API**: May need adjustment based on actual library used
3. **Timer Loop**: Coroutine-based timer check may need refinement
4. **Context Variables**: Some context variable updates may need special handling (e.g., datetime.now())

## Migration Path

If migrating from Python:

1. **Test MQTT Library**: Verify MQTT library works with your broker
2. **Adjust Conditions**: Some Python expressions may need Lua equivalents
3. **Test Timers**: Verify timer behavior matches Python version
4. **Test Actions**: Verify all action types work correctly
5. **Performance Test**: Compare memory and CPU usage

## Dependencies Summary

- **dkjson** - JSON encoding/decoding (required)
- **luasocket** - Socket operations, timers (required)
- **mqtt** or **lua-mqtt** - MQTT client (required)

## File Structure

```
bedroom_presence_monitor_lua/
├── lib_state_machine/          # Generic (reusable)
│   ├── state_machine.lua
│   ├── state_machine_engine.lua
│   ├── timer_manager.lua
│   └── helpers.lua
├── home_esp04/                  # Bedroom-specific
│   └── ingester.lua
├── bedroom_presence_monitor.lua # Bedroom-specific config
├── main.lua                     # Entry point
├── setup.sh                     # Setup script
├── README.md                    # Documentation
└── IMPLEMENTATION_NOTES.md      # This file
```

## Next Steps

1. Install dependencies: `./setup.sh`
2. Test MQTT connection
3. Adjust MQTT library API if needed
4. Test state transitions
5. Test timers
6. Compare performance with Python version

