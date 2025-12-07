# Building Standalone Binary

This document explains how to create a standalone binary for `bedroom_presence_monitor_lua` that includes all dependencies.

## Quick Start

```bash
./build_standalone.sh
```

The script will:
1. Check for `luastatic` (recommended tool)
2. Offer to install it if not found
3. Build a standalone binary that includes:
   - Lua interpreter
   - All source files
   - All dependencies (mqtt, dkjson, luasocket)

## Methods

### Method 1: luastatic (Recommended)

**Installation:**
```bash
luarocks install luastatic
```

**Build:**
```bash
./build_standalone.sh
```

This creates a single executable `bedroom_presence_monitor` that:
- ✅ Includes Lua interpreter
- ✅ Includes all source files
- ✅ Includes all dependencies
- ✅ No external dependencies required
- ✅ Can run on any Linux system (same architecture)

**Requirements:**
- `liblua5.3-dev` (or equivalent)
- `gcc`
- `luastatic` (installed via luarocks)

### Method 2: Portable Bundle (Fallback)

If `luastatic` is not available, the script creates a portable bundle:
- All source files
- All dependencies
- Wrapper script

**Limitations:**
- Requires Lua to be installed on target system
- Not a true standalone binary

## Output

### Standalone Binary (luastatic)
- **File:** `bedroom_presence_monitor`
- **Size:** ~200-500 KB (includes Lua interpreter)
- **Location:** Project root directory
- **Usage:** `./bedroom_presence_monitor --broker <host> --port <port>`

### Portable Bundle (fallback)
- **Directory:** `build_standalone/`
- **Executable:** `build_standalone/bedroom_presence_monitor`
- **Size:** ~100-200 KB (source + dependencies)
- **Usage:** `./build_standalone/bedroom_presence_monitor --broker <host> --port <port>`

## Dependencies Included

The standalone binary includes:
- ✅ `mqtt` library (luamqtt)
- ✅ `dkjson` (JSON encoding/decoding)
- ✅ `luasocket` (network operations)
- ✅ All application source files

## Testing

After building, test the standalone binary:

```bash
./bedroom_presence_monitor --broker 192.168.4.16 --port 1883
```

Or for the portable bundle:

```bash
./build_standalone/bedroom_presence_monitor --broker 192.168.4.16 --port 1883
```

## Troubleshooting

### "luastatic not found"
```bash
luarocks install luastatic
```

### "Lua static library not found"
```bash
sudo apt-get install liblua5.3-dev
```

### "Lua headers not found"
```bash
sudo apt-get install liblua5.3-dev
```

### Build fails with linking errors
- Ensure all required libraries are installed
- Check that Lua static library exists: `find /usr/lib* -name "liblua5.3.a"`
- Check that headers exist: `find /usr/include -name "lua.h"`

## Comparison: Binary Sizes

| Method | Size | Standalone | Notes |
|--------|------|------------|-------|
| **luastatic** | ~200-500 KB | ✅ Yes | Includes Lua interpreter |
| **Portable Bundle** | ~100-200 KB | ⚠️ No | Requires Lua on target |
| **Source Code** | ~64 KB | ⚠️ No | Requires Lua + dependencies |
| **Compiled Bytecode** | ~46 KB | ⚠️ No | Requires Lua + dependencies |

## Advantages of Standalone Binary

1. **No Dependencies:** Runs on any Linux system (same architecture)
2. **Easy Deployment:** Single file to copy
3. **Version Control:** Includes specific Lua version
4. **Security:** No external dependencies to manage
5. **Portability:** Can be distributed without installation

## Limitations

1. **Architecture Specific:** Must build for target architecture
2. **Size:** Larger than source (includes interpreter)
3. **Debugging:** Harder to debug (no source line numbers)

## Cross-Compilation

To build for a different architecture, you'll need:
- Cross-compilation toolchain
- Target architecture's Lua static library
- Modify build script to use cross-compiler

Example for ARM:
```bash
CC=arm-linux-gnueabihf-gcc ./build_standalone.sh
```

## Next Steps

1. **Build standalone binary:** `./build_standalone.sh`
2. **Test locally:** `./bedroom_presence_monitor --broker <host> --port <port>`
3. **Deploy:** Copy binary to target system
4. **Run:** Execute on target system (no installation needed)

---

For more information, see the main README.md

