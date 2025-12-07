# Static Linking C Extensions for Dependency-Free Binaries

This document explains how to statically link C extension libraries (like `socket.core`) into your Lua binary to create a fully dependency-free, portable executable.

## Table of Contents

1. [Why Static Linking?](#why-static-linking)
2. [Understanding C Extensions](#understanding-c-extensions)
3. [The Challenge](#the-challenge)
4. [Solution: Static Linking](#solution-static-linking)
5. [Step-by-Step Process](#step-by-step-process)
6. [Real-World Example: socket.core](#real-world-example-socketcore)
7. [Best Practices](#best-practices)
8. [Common Issues and Solutions](#common-issues-and-solutions)
9. [Comparison: Static vs Dynamic](#comparison-static-vs-dynamic)

## Why Static Linking?

### The Problem

Lua programs often depend on C extension libraries (`.so` files) that provide:
- **Network operations** (luasocket)
- **JSON parsing** (lua-cjson)
- **Cryptography** (lua-openssl)
- **Database access** (lua-sqlite3)
- **Other system functions**

These extensions are typically:
- **Shared libraries** (`.so` files) loaded at runtime
- **Architecture-specific** (x86-64, ARM, etc.)
- **Require external files** alongside your binary
- **Not portable** without the `.so` files

### The Goal

Create a **single binary file** that:
- ✅ Contains all code (Lua + C extensions)
- ✅ Requires no external `.so` files
- ✅ Works on any compatible system
- ✅ Easy to distribute and deploy

## Understanding C Extensions

### What Are C Extensions?

C extensions are compiled libraries that:
1. **Extend Lua** with C functions
2. **Provide system access** (sockets, files, etc.)
3. **Offer performance** for critical operations
4. **Use the Lua C API** to interface with Lua

### How They Work

```c
// Example: socket.core C extension
#include <lua.h>
#include <lauxlib.h>

// Lua initialization function (required)
int luaopen_socket_core(lua_State *L) {
    // Register functions with Lua
    luaL_newlib(L, socket_funcs);
    return 1;
}
```

**Key Points**:
- Must export `luaopen_<name>` function
- Uses Lua C API to create tables/functions
- Loaded via `package.loadlib()` or `require()`

### Loading Mechanisms

#### Dynamic Loading (Default)

```lua
-- Runtime loading from .so file
local loader = package.loadlib("socket/core.so", "luaopen_socket_core")
local socket_core = loader()
```

**Problems**:
- Requires `.so` file to exist
- File must be in correct location
- Not portable

#### Static Linking (Our Solution)

```c
// Link socket.core into binary at compile time
// Symbol available directly: luaopen_socket_core
```

**Benefits**:
- No external files needed
- Fully portable
- Single binary

## The Challenge

### Why luastatic Doesn't Handle This Automatically

`luastatic` is designed to:
- ✅ Embed Lua bytecode
- ✅ Link Lua interpreter statically
- ✅ Create custom module loader

But it **cannot**:
- ❌ Automatically convert `.so` files to static libraries
- ❌ Know which C extensions you need
- ❌ Handle C extension dependencies

### The Gap

```
luastatic workflow:
Lua files → Bytecode → Embedded in binary ✅

C extensions:
.so files → ??? → Need manual conversion ❌
```

## Solution: Static Linking

### Overview

Convert C extension from shared library (`.so`) to static library (`.a`) and link it into the binary.

### Process Flow

```
1. Source Code (.c files)
   ↓
2. Compile to Object Files (.o)
   ↓
3. Create Static Library (.a)
   ↓
4. Link into Binary
   ↓
5. Single Executable (no .so needed)
```

## Step-by-Step Process

### Step 1: Obtain Source Code

C extensions are distributed as:
- **LuaRocks packages** (`.src.rock` files)
- **Source repositories** (GitHub, etc.)

```bash
# Download source via LuaRocks
luarocks download <package-name>

# Extract
luarocks unpack <package-name>-<version>.src.rock
```

**Example**:
```bash
luarocks download luasocket
luarocks unpack luasocket-3.1.0-1.src.rock
# Source extracted to: /tmp/luasocket-3.1.0-1/
```

### Step 2: Identify Source Files

Find all C source files needed for the extension:

```bash
# Find C files (exclude platform-specific)
find <source-dir> -name "*.c" | \
    grep -v -E "(windows|win32|wsocket|test)"
```

**Important**: Exclude:
- Windows-specific files (`wsocket.c`, `win32.c`)
- Test files (`test_*.c`)
- Platform-specific code

**Example for luasocket**:
```
luasocket/src/
├── luasocket.c      ✅ Core
├── usocket.c        ✅ Unix sockets
├── tcp.c            ✅ TCP
├── udp.c            ✅ UDP
├── timeout.c        ✅ Timeouts
├── buffer.c         ✅ Buffering
├── auxiliar.c       ✅ Utilities
├── except.c         ✅ Error handling
├── inet.c           ✅ Internet functions
├── select.c         ✅ Select/poll
├── wsocket.c        ❌ Windows (exclude)
└── serial.c         ⚠️  Optional
```

### Step 3: Compile to Object Files

Compile each C file with:
- Lua headers (`-I/usr/include/lua5.3`)
- Position-independent code (`-fPIC`)
- Optimization (`-O2`)

```bash
for c_file in *.c; do
    gcc -c "$c_file" \
        -o "${c_file%.c}.o" \
        -I/usr/include/lua5.3 \
        -fPIC \
        -O2 \
        -Wall
done
```

**Key Flags**:
- `-c`: Compile only (don't link)
- `-fPIC`: Position-independent code (required for libraries)
- `-O2`: Optimization
- `-I<path>`: Include Lua headers

### Step 4: Create Static Library

Use `ar` (archive) to create static library:

```bash
ar rcs libsocket_core.a *.o
```

**What this does**:
- `r`: Insert/replace files
- `c`: Create archive if doesn't exist
- `s`: Write index (for faster linking)

**Result**: `libsocket_core.a` (static library)

### Step 5: Link into Binary

Add static library to luastatic command:

```bash
luastatic main.lua ... \
    libsocket_core.a \
    liblua5.3.a \
    -I/usr/include/lua5.3 \
    -lm -ldl
```

**Important**: Static libraries must come **before** the Lua library in the command.

### Step 6: Initialize in Lua Code

The statically linked extension needs to be initialized:

```lua
-- Option 1: Direct call (if symbol available)
local socket_core = luaopen_socket_core()

-- Option 2: Via package.loaded (if registered)
local socket_core = require("socket.core")

-- Option 3: Manual initialization
-- (Implementation depends on your setup)
```

## Real-World Example: socket.core

### Background

`socket.core` is the C extension for luasocket, providing:
- TCP/UDP sockets
- Network I/O
- Timeout handling
- Connection management

### Our Implementation

#### 1. Download and Extract

```bash
luarocks download luasocket
luarocks unpack luasocket-3.1.0-1.src.rock
# Extracted to: /tmp/luasocket-3.1.0-1/luasocket/
```

#### 2. Find Source Files

```bash
cd /tmp/luasocket-3.1.0-1/luasocket/src
ls *.c
# luasocket.c, usocket.c, tcp.c, udp.c, timeout.c, ...
```

**Excluded**:
- `wsocket.c` (Windows-specific)
- `serial.c` (optional, not needed for basic sockets)

#### 3. Compile

```bash
# Compile each file
gcc -c luasocket.c -o luasocket.o -I/usr/include/lua5.3 -fPIC -O2
gcc -c usocket.c -o usocket.o -I/usr/include/lua5.3 -fPIC -O2
# ... (repeat for all files)
```

#### 4. Create Library

```bash
ar rcs libsocket_core.a *.o
```

**Result**: `libsocket_core.a` (~172KB)

#### 5. Link

```bash
luastatic main.lua ... \
    libsocket_core.a \
    liblua5.3.a \
    ...
```

#### 6. Verify

```bash
# Check symbol is in binary
nm binary | grep luaopen_socket_core
# Output: 000000000000b880 T luaopen_socket_core

# Test (should work without socket/core.so)
rm -rf socket/
./binary --broker test --port 1234
# ✅ Works!
```

### Results

| Metric | Dynamic | Static |
|--------|---------|--------|
| Binary size | 476KB | 556KB |
| External files | `socket/core.so` (84KB) | None |
| Total size | 560KB (2 files) | 556KB (1 file) |
| Portability | Requires .so file | Fully portable |

## Best Practices

### 1. Identify Required Files

**Do**:
- ✅ Include all core functionality files
- ✅ Check dependencies between files
- ✅ Test with minimal set first

**Don't**:
- ❌ Include platform-specific files
- ❌ Include test files
- ❌ Include optional features you don't need

### 2. Compilation Flags

**Recommended**:
```bash
gcc -c file.c \
    -I/usr/include/lua5.3 \
    -fPIC \          # Required for libraries
    -O2 \            # Optimization
    -Wall \          # Warnings
    -Wextra          # More warnings
```

**For size optimization**:
```bash
-Os \                # Optimize for size
-s                   # Strip symbols (after linking)
```

### 3. Library Organization

**Structure**:
```
build_static/
├── libsocket_core.a
├── libcjson.a
└── libother.a
```

**Naming**:
- Use consistent naming: `lib<name>_core.a`
- Makes it clear what each library provides

### 4. Error Handling

**Check for missing files**:
```bash
if [ ! -f "libsocket_core.a" ]; then
    echo "Error: Static library not found"
    exit 1
fi
```

**Verify symbols**:
```bash
nm libsocket_core.a | grep luaopen
# Should show: luaopen_socket_core
```

### 5. Testing

**Test on clean system**:
```bash
# Copy binary to system without Lua
scp binary user@remote:/tmp/
ssh user@remote /tmp/binary
# Should work without any .so files
```

**Verify dependencies**:
```bash
ldd binary
# Should only show system libraries (libc, libm)
# Should NOT show socket/core.so
```

## Common Issues and Solutions

### Issue 1: Missing Lua Headers

**Error**: `fatal error: lua.h: No such file or directory`

**Solution**:
```bash
# Find headers
find /usr/include -name "lua.h"

# Install if missing
sudo apt-get install liblua5.3-dev
```

### Issue 2: Platform-Specific Code

**Error**: Compilation errors for Windows-specific code

**Solution**:
```bash
# Exclude platform-specific files
grep -v -E "(windows|win32|wsocket)" file_list
```

### Issue 3: Missing Dependencies

**Error**: Undefined references when linking

**Solution**:
```bash
# Check what the extension needs
ldd socket/core.so
# Add missing libraries to linker flags
```

### Issue 4: Symbol Not Found

**Error**: `luaopen_socket_core` not found in binary

**Solution**:
```bash
# Verify library has symbol
nm libsocket_core.a | grep luaopen

# Check linking order (static libs before Lua lib)
luastatic ... libsocket_core.a liblua5.3.a ...
```

### Issue 5: Initialization Failure

**Error**: Extension doesn't work even though linked

**Solution**:
```lua
-- Ensure proper initialization
local ok, socket_core = pcall(function()
    return require("socket.core")
end)

if not ok then
    -- Try manual initialization
    -- (implementation depends on setup)
end
```

### Issue 6: Binary Too Large

**Problem**: Static linking increases binary size significantly

**Solutions**:
1. **Strip symbols**: `strip binary`
2. **Optimize for size**: `-Os` instead of `-O2`
3. **Use dynamic loading** for large extensions
4. **Exclude unused features**

## Comparison: Static vs Dynamic

### Static Linking

**Pros**:
- ✅ Single binary file
- ✅ No external dependencies
- ✅ Fully portable
- ✅ Easier deployment

**Cons**:
- ❌ Larger binary size
- ❌ More complex build process
- ❌ Rebuild needed for updates
- ❌ All code in one file

**Best for**:
- Distribution to end users
- Embedded systems
- Systems without package managers
- Maximum portability

### Dynamic Loading

**Pros**:
- ✅ Smaller binary
- ✅ Easier updates (replace .so)
- ✅ Shared libraries (memory efficient)
- ✅ Simpler build

**Cons**:
- ❌ Requires external files
- ❌ Less portable
- ❌ Deployment complexity
- ❌ Path management

**Best for**:
- Development
- Systems with package managers
- When size matters
- Frequent updates

### Hybrid Approach

You can support both:

```lua
-- Try static first, fall back to dynamic
local socket_core = try_static_load() or try_dynamic_load()
```

## Advanced Topics

### Multiple C Extensions

When linking multiple extensions:

```bash
luastatic main.lua ... \
    libsocket_core.a \
    libcjson.a \
    libssl.a \
    liblua5.3.a \
    ...
```

**Order matters**: Extensions before Lua library.

### Cross-Compilation

For different architectures:

```bash
# Set cross-compiler
export CC="arm-linux-gnueabihf-gcc"

# Use architecture-specific Lua library
LUA_LIB="/path/to/arm/liblua.a"

# Build
./build_static_extension.sh luasocket
```

### Debugging Static Extensions

**Check symbols**:
```bash
nm libsocket_core.a | grep -E "(T|U)" | head -20
# T = defined (text)
# U = undefined (needs external)
```

**Verify linking**:
```bash
ldd binary  # Should not show extension .so files
nm binary | grep luaopen  # Should show extension symbols
```

## Summary

Static linking C extensions enables:
- **Dependency-free binaries**: No external `.so` files
- **Full portability**: Single file distribution
- **Simpler deployment**: Just copy and run

**Key Steps**:
1. Obtain source code
2. Compile to object files
3. Create static library (`.a`)
4. Link into binary
5. Initialize in Lua code

**Tools**:
- `gcc`: Compilation
- `ar`: Archive creation
- `nm`: Symbol inspection
- `ldd`: Dependency checking

**Result**: A truly standalone, portable Lua application.

