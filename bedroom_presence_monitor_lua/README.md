# Bedroom Presence Monitor - Lua Implementation

Lua implementation of the bedroom presence state machine monitor.

## Features

- **Small Footprint:** ~2-5 MB RSS (vs Python's 23 MB)
- **Fast Startup:** ~0.01-0.05s (vs Python's 0.5-1.0s)
- **Minimal Binary:** ~200 KB standalone
- **Easy to Modify:** Interpreted, no compilation needed

## Project Structure

```
bedroom_presence_monitor_lua/
├── lib_state_machine/          # Generic state machine library
│   ├── state_machine.lua        # Core state machine classes
│   ├── state_machine_engine.lua # Message processing engine
│   ├── timer_manager.lua       # Timer management
│   └── helpers.lua             # Helper functions
├── home_esp04/                  # Bedroom-specific components
│   └── ingester.lua            # Payload ingester
├── bedroom_presence_monitor.lua # State machine configuration
├── main.lua                   # Entry point with MQTT client
└── README.md                    # This file
```

## Dependencies

### Required Lua Libraries

1. **dkjson** - JSON encoding/decoding
   ```bash
   luarocks install dkjson
   ```

2. **lua-mqtt** or **mqtt** - MQTT client
   ```bash
   luarocks install mqtt
   ```
   Or use `lua-mqtt`:
   ```bash
   luarocks install lua-mqtt
   ```

3. **luasocket** - Socket operations (for timers)
   ```bash
   luarocks install luasocket
   ```

### Installation

Dependencies are already installed locally! See `DEPENDENCIES_INSTALLED.md` for details.

If you need to reinstall:

```bash
# Install dependencies locally (for Lua 5.3)
luarocks install --local dkjson --lua-version=5.3
luarocks install --local luasocket --lua-version=5.3
luarocks install --local luamqtt --lua-version=5.3
```

**Note:** The MQTT library is loaded as `require("mqtt")` (not "luamqtt").

## Running

### Basic Usage (Recommended)

Use the provided `run.sh` script which automatically sets up the Lua path:

```bash
./run.sh --broker 192.168.4.16 --port 1883
```

### Manual Usage

If you prefer to run manually, set the environment variables first:

```bash
export LUA_PATH="/home/use/.luarocks/share/lua/5.3/?.lua;/home/use/.luarocks/share/lua/5.3/?/init.lua;./?.lua;./?/init.lua;;"
export LUA_CPATH="/home/use/.luarocks/lib/lua/5.3/?.so;;"
lua main.lua --broker 192.168.4.16 --port 1883
```

### With Authentication

```bash
lua main.lua --broker 192.168.4.16 --port 1883 --username user --password pass
```

### Command Line Arguments

- `--broker` - MQTT broker hostname (default: 192.168.4.16)
- `--port` - MQTT broker port (default: 1883)
- `--username` - MQTT username (optional)
- `--password` - MQTT password (optional)

## State Publishing

State changes are published to: `analysis/bedroom_presence_monitor`

The published message format:
```json
{
    "state_machine": "bedroom_presence_monitor",
    "current_state": "state_name",
    "timestamp": "ISO timestamp",
    "change": {
        "old_state": "previous_state",
        "new_state": "current_state"
    },
    "topic": "mqtt/topic/that/triggered/change"
}
```

## Architecture

### Generic Components (`lib_state_machine/`)

These are reusable across different state machine applications:

- **state_machine.lua** - Core state machine classes (State, Transition, Timer, Action, EventHandler)
- **state_machine_engine.lua** - Engine that processes messages and maintains state
- **timer_manager.lua** - Timer management with expiration checking
- **helpers.lua** - Generic helper functions for evaluation

### Bedroom-Specific Components

- **home_esp04/ingester.lua** - Payload ingester for home/esp04 topics
- **bedroom_presence_monitor.lua** - State machine configuration (states, transitions, timers, handlers)
- **main.lua** - MQTT client integration and main loop

## State Machine Behavior

### Sensor Characteristics
The body sensor only detects **movement**, not continuous presence. It sends:
- `1` when movement is detected
- `0` when no movement is detected (but person might still be present)

### State Transitions

1. **EMPTY → OCCUPIED**: When body sensor detects movement (`1`)
   - Immediately transitions to OCCUPIED
   - Starts 30-second inactivity timer

2. **OCCUPIED → EMPTY**: Three scenarios:
   - **Delayed Transition**: When sensor sends `0` (no movement), waits 30 seconds before transitioning to EMPTY
   - **Timeout Transition**: If no movement detected during the last 30 seconds → automatically transitions to EMPTY
   - **Immediate Transition**: If already in delay period and sensor confirms `0` again, transition proceeds

3. **Health-based transitions**: Device health issues trigger UNKNOWN state

### Timing Configuration
- **Empty Delay**: 30 seconds - delay before transitioning to EMPTY when sensor reports no movement
- **Inactivity Timeout**: 30 seconds - checks if no movement detected during the last 30 seconds

## Comparison with Python Implementation

| Metric | Python | Lua |
|--------|--------|-----|
| **RSS Memory** | 23 MB | 2-5 MB |
| **Startup Time** | 0.5-1.0s | 0.01-0.05s |
| **Binary Size** | N/A | ~200 KB |
| **Performance** | Baseline | 5-30x faster (with LuaJIT) |

## Development

### Adding New States/Transitions

Edit `bedroom_presence_monitor.lua` to add:
- New states using `StateMachine.State:new()`
- New transitions using `StateMachine.Transition:new()`
- New timers using `StateMachine.Timer:new()`
- New event handlers using `StateMachine.EventHandler:new()`

### Extending the Generic Library

The generic components in `lib_state_machine/` can be reused for other state machine applications. They are designed to be business-logic-free.

## Troubleshooting

### MQTT Connection Issues

- Check broker address and port
- Verify network connectivity
- Check MQTT credentials if using authentication

### Timer Issues

- Ensure `luasocket` is installed
- Check that timer check loop is running (every 100ms)

### JSON Parsing Issues

- Ensure `dkjson` is installed
- Check payload format matches expected schema

## License

Same as Python implementation.

