# Dependencies Installation Summary

## Installation Date
2025-12-07

## Installed Packages

All packages installed locally in `/home/use/.luarocks` for Lua 5.3:

1. **dkjson** (2.8-1)
   - JSON encoding/decoding library
   - Location: `/home/use/.luarocks/share/lua/5.3/dkjson.lua`

2. **luasocket** (3.1.0-1)
   - Socket operations and timers
   - Location: `/home/use/.luarocks/share/lua/5.3/socket.lua`
   - Binary modules in `/home/use/.luarocks/lib/lua/5.3/socket/`

3. **luamqtt** (3.4.3-1)
   - MQTT client library
   - Location: `/home/use/.luarocks/share/lua/5.3/mqtt/`
   - Use `require("mqtt")` to load

## Environment Variables

To run the Lua scripts, set these environment variables:

```bash
export LUA_PATH="/home/use/.luarocks/share/lua/5.3/?.lua;/home/use/.luarocks/share/lua/5.3/?/init.lua;./?.lua;./?/init.lua;;"
export LUA_CPATH="/home/use/.luarocks/lib/lua/5.3/?.so;;"
```

Or use the provided `run.sh` script which sets these automatically.

## Verification

Run the test script to verify all dependencies:

```bash
./run.sh test_dependencies.lua
```

Or manually:

```bash
LUA_PATH="/home/use/.luarocks/share/lua/5.3/?.lua;/home/use/.luarocks/share/lua/5.3/?/init.lua;./?.lua;./?/init.lua;;" \
LUA_CPATH="/home/use/.luarocks/lib/lua/5.3/?.so;;" \
lua test_dependencies.lua
```

## Running the Application

Use the run script:

```bash
./run.sh --broker 192.168.4.16 --port 1883
```

Or manually with environment variables:

```bash
LUA_PATH="/home/use/.luarocks/share/lua/5.3/?.lua;/home/use/.luarocks/share/lua/5.3/?/init.lua;./?.lua;./?/init.lua;;" \
LUA_CPATH="/home/use/.luarocks/lib/lua/5.3/?.so;;" \
lua main.lua --broker 192.168.4.16 --port 1883
```

## Notes

- All packages are installed for **Lua 5.3**
- Packages are installed **locally** (not system-wide)
- The `run.sh` script automatically sets up the environment
- MQTT library is loaded as `require("mqtt")` (not "luamqtt")

