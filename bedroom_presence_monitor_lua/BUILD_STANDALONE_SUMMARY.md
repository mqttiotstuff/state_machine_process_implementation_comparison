# Standalone Binary Build Summary

## Script Created: `build_standalone.sh`

This script creates a standalone binary for `bedroom_presence_monitor_lua` that includes all dependencies.

## Usage

### Basic Usage
```bash
./build_standalone.sh
```

### Auto-install luastatic
```bash
AUTO_INSTALL=1 ./build_standalone.sh
```

## What It Does

1. **Checks for luastatic** (recommended tool for standalone binaries)
2. **Offers to install** if not found (or auto-installs if `AUTO_INSTALL=1`)
3. **Builds standalone binary** using one of these methods:
   - **Method 1:** luastatic (creates true standalone binary)
   - **Method 2:** luapak (alternative tool)
   - **Method 3:** Portable bundle (fallback, requires Lua on target)

## Output

### With luastatic (Recommended)
- **File:** `bedroom_presence_monitor`
- **Type:** True standalone binary
- **Size:** ~200-500 KB
- **Includes:** Lua interpreter + all source + all dependencies
- **Requirements:** None (runs on any Linux system, same architecture)

### Portable Bundle (Fallback)
- **Directory:** `build_standalone/`
- **Type:** Bundle with wrapper script
- **Size:** ~100-200 KB
- **Includes:** All source + all dependencies
- **Requirements:** Lua must be installed on target system

## Dependencies Included

The standalone binary includes:
- ✅ `mqtt` library (luamqtt) - MQTT client
- ✅ `dkjson` - JSON encoding/decoding
- ✅ `luasocket` - Network operations (via mqtt)
- ✅ All application source files:
  - `main.lua`
  - `bedroom_presence_monitor.lua`
  - `lib_state_machine/*.lua`
  - `home_esp04/*.lua`

## Requirements

### For Building
- `liblua5.3-dev` (or equivalent)
- `gcc`
- `luastatic` (installed via `luarocks install luastatic`)

### For Running
- **Standalone binary:** None (completely self-contained)
- **Portable bundle:** Lua 5.3 must be installed

## Installation Steps

1. **Install Lua development files:**
   ```bash
   sudo apt-get install liblua5.3-dev
   ```

2. **Install luastatic:**
   ```bash
   luarocks install luastatic
   ```

3. **Build standalone binary:**
   ```bash
   ./build_standalone.sh
   ```

4. **Test:**
   ```bash
   ./bedroom_presence_monitor --broker 192.168.4.16 --port 1883
   ```

## Comparison

| Method | Binary Type | Size | Standalone | Requirements |
|--------|------------|------|------------|--------------|
| **luastatic** | True binary | ~200-500 KB | ✅ Yes | None |
| **Portable Bundle** | Script + files | ~100-200 KB | ⚠️ No | Lua 5.3 |
| **Source Code** | Scripts | ~64 KB | ⚠️ No | Lua + deps |
| **Bytecode** | Compiled | ~46 KB | ⚠️ No | Lua + deps |

## Advantages

1. **No Dependencies:** True standalone binary runs without any installation
2. **Easy Deployment:** Single file to copy and run
3. **Version Control:** Includes specific Lua version
4. **Security:** No external dependencies to manage
5. **Portability:** Can be distributed without installation

## Limitations

1. **Architecture Specific:** Must build for target architecture
2. **Size:** Larger than source (includes interpreter)
3. **Debugging:** Harder to debug (no source line numbers in binary)

## Files Created

- `build_standalone.sh` - Build script
- `README_STANDALONE.md` - Detailed documentation
- `bedroom_presence_monitor` - Standalone binary (if luastatic used)
- `build_standalone/` - Portable bundle directory (if fallback used)

## Next Steps

1. Run `./build_standalone.sh`
2. If luastatic not found, install it: `luarocks install luastatic`
3. Run script again to create true standalone binary
4. Test the binary: `./bedroom_presence_monitor --broker <host> --port <port>`
5. Deploy to target system (no installation needed!)

---

For detailed information, see `README_STANDALONE.md`

