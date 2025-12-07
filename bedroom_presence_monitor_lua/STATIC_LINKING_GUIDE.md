# Static Linking Guide for socket.core

## Overview

This guide explains how to statically link `socket.core` into the standalone binary, eliminating the need for the `socket/core.so` file and making the program fully portable.

## Benefits of Static Linking

✅ **Fully Standalone**: No external `.so` files needed  
✅ **Better Portability**: Single binary file  
✅ **Simpler Deployment**: No need to manage `socket/core.so` separately  
✅ **Slightly Larger Binary**: ~556KB vs ~476KB (adds ~80KB)

## Building with Static Linking

### Step 1: Build Static socket.core Library

```bash
./build_static_socket.sh
```

This script:
- Downloads luasocket source code
- Compiles socket.core as a static library (`libsocket_core.a`)
- Places it in `build_static_socket/libsocket_core.a`

### Step 2: Build Standalone Binary

```bash
./build_standalone.sh
```

The build script automatically:
- Detects the static library
- Links it into the binary
- Creates a fully standalone executable

## How It Works

### Static Library Creation

The `build_static_socket.sh` script:
1. Downloads luasocket source via `luarocks download`
2. Extracts the source code
3. Compiles all socket C files (excluding Windows-specific files)
4. Creates a static library archive (`.a` file)

### Linking Process

When `build_standalone.sh` runs:
1. Checks for `build_static_socket/libsocket_core.a`
2. If found, adds it to the `luastatic` command
3. Links it statically into the final binary

### Runtime Initialization

The `socket_compat.lua` module:
1. First tries `require("socket.core")` (if available)
2. Falls back to `package.loadlib()` for dynamic loading
3. Works with both static and dynamic linking

## Verification

### Check Static Linking

```bash
# Check if luaopen_socket_core is in the binary
nm ./bedroom_presence_monitor | grep luaopen_socket_core

# Check dependencies (should NOT include socket/core.so)
ldd ./bedroom_presence_monitor

# Check binary size
ls -lh ./bedroom_presence_monitor
```

### Test the Binary

```bash
# Test without socket/core.so (should work if statically linked)
rm -rf socket/
./bedroom_presence_monitor --broker test --port 1234
```

## Comparison

| Method | Binary Size | External Files | Portability |
|--------|------------|---------------|-------------|
| Dynamic Loading | ~476KB | `socket/core.so` (84KB) | Good (2 files) |
| Static Linking | ~556KB | None | Excellent (1 file) |

## Troubleshooting

### Static Library Not Found

If you see:
```
⚠ Static socket.core library not found, will use dynamic loading
```

Solution:
```bash
./build_static_socket.sh
```

### Compilation Errors

If `build_static_socket.sh` fails:
- Ensure you have `gcc` and Lua development headers
- Install: `sudo apt-get install liblua5.3-dev gcc`

### Symbol Not Found

If the binary can't find `luaopen_socket_core`:
- Check: `nm ./bedroom_presence_monitor | grep luaopen_socket_core`
- Rebuild: `rm -f bedroom_presence_monitor && ./build_standalone.sh`

## Notes

- Static linking increases binary size by ~80KB
- The binary is still architecture-specific (x86-64)
- All Lua code remains embedded in the binary
- No runtime dependencies on external libraries (except system libs)

