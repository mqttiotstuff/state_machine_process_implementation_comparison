# Binary Dependencies Analysis

## Overview

Analysis of the standalone binary `bedroom_presence_monitor` and its dynamic library dependencies, including runtime `dlopen` calls.

## Static Dependencies (ldd)

The binary has minimal static dependencies:

```
linux-vdso.so.1 (0x00007ffe4aa97000)  - Virtual Dynamic Shared Object (kernel-provided)
libm.so.6 => /lib/x86_64-linux-gnu/libm.so.6  - Math library
libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6  - Standard C library
/lib64/ld-linux-x86-64.so.2  - Dynamic linker/loader
```

### Analysis

- **linux-vdso.so.1**: Virtual DSO provided by the kernel, always available
- **libm.so.6**: Standard math library (sin, cos, sqrt, etc.) - required by Lua
- **libc.so.6**: Standard C library (GNU libc) - required by all programs
- **ld-linux-x86-64.so.2**: Dynamic linker - required for loading shared libraries

**All dependencies are standard system libraries** available on any modern Linux distribution.

## Dynamic Library Loading (dlopen)

The binary uses `dlopen`/`dlsym`/`dlclose` functions from glibc:

```
0000000000000000      DF *UND*	0000000000000000 (GLIBC_2.34) dlopen
0000000000000000      DF *UND*	0000000000000000 (GLIBC_2.34) dlsym
0000000000000000      DF *UND*	0000000000000000 (GLIBC_2.34) dlclose
```

### Runtime Library Loading

The binary dynamically loads `socket.core.so` at runtime through Lua's `package.loadlib`:

**Location**: `lib_state_machine/socket_compat.lua` (lines 64-84)

**Loading Strategy**:
1. First tries `require("socket.core")` (if luasocket is installed)
2. Falls back to `package.loadlib()` with these paths (in order):
   - `./socket/core.so` (relative to binary - **for standalone mode**)
   - `socket/core.so` (alternative relative path)
   - `/usr/lib/x86_64-linux-gnu/lua/5.3/socket/core.so`
   - `/usr/lib/lua/5.3/socket/core.so`
   - `/usr/local/lib/lua/5.3/socket/core.so`

**Implementation**:
```lua
local ok, loader = pcall(function() 
    return package.loadlib(path, "luaopen_socket_core") 
end)
```

This calls `dlopen()` internally to load the `.so` file and `dlsym()` to find the `luaopen_socket_core` symbol.

## socket.core.so Dependencies

The `socket/core.so` file has its own dependencies:

```
linux-vdso.so.1 (0x00007ffe021be000)
libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6
/lib64/ld-linux-x86-64.so.2
```

**Analysis**: Only depends on standard system libraries (libc), no additional dependencies.

## Deployment Requirements

### For Standalone Binary

1. **Binary**: `bedroom_presence_monitor`
2. **C Extension**: `socket/core.so` (must be in `./socket/core.so` relative to binary)
3. **System Libraries** (usually already present):
   - `libm.so.6` (math library)
   - `libc.so.6` (C library)
   - `ld-linux-x86-64.so.2` (dynamic linker)

### Portability Considerations

✅ **Highly Portable**: The binary only depends on standard system libraries available on all Linux distributions.

⚠️ **Architecture-Specific**: 
- Binary is compiled for x86-64 (64-bit)
- `socket/core.so` must match the binary architecture
- Cannot run on ARM, 32-bit x86, or other architectures

✅ **No External Dependencies**: 
- No need for Lua interpreter installed
- No need for luarocks or Lua packages
- All Lua code is embedded in the binary

## Verification Commands

```bash
# Check static dependencies
ldd ./bedroom_presence_monitor

# Check dlopen symbols
objdump -T ./bedroom_presence_monitor | grep dlopen

# Check socket.core.so dependencies
ldd ./socket/core.so

# Verify binary type
file ./bedroom_presence_monitor
```

## Summary

- **Static Dependencies**: Minimal (libm, libc, ld-linux) - all standard system libraries
- **Dynamic Loading**: Uses `dlopen` to load `socket/core.so` at runtime
- **Portability**: High (works on any x86-64 Linux with standard libraries)
- **Standalone**: Yes (no external Lua installation required)
- **Architecture**: x86-64 only

