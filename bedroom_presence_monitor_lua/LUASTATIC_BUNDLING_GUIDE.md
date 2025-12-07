# Complete Guide: Creating Bundled Lua Programs with luastatic

This guide documents the proper way to create standalone, bundled Lua programs using `luastatic`, based on real-world experience building a production application.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Overview](#overview)
3. [Project Structure](#project-structure)
4. [Dependency Types](#dependency-types)
5. [Build Process](#build-process)
6. [Scripts and Logic](#scripts-and-logic)
7. [Best Practices](#best-practices)
8. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software

```bash
# Lua development libraries (static)
sudo apt-get install liblua5.3-dev  # or liblua5.1-dev, liblua5.2-dev, etc.

# Build tools
sudo apt-get install gcc make

# LuaRocks (for dependency management)
sudo apt-get install luarocks

# luastatic (bundling tool)
luarocks install luastatic
```

### System Requirements

- Linux (x86-64, ARM, etc. - must match target architecture)
- GCC compiler
- Static Lua library (`liblua5.3.a` or equivalent)
- Lua headers (`/usr/include/lua5.3/` or equivalent)

### Verify Prerequisites

```bash
# Check Lua static library
find /usr/lib* -name "liblua*.a"

# Check Lua headers
find /usr/include -name "lua.h"

# Check luastatic
which luastatic || luarocks install luastatic
```

## Overview

`luastatic` creates standalone executables by:
1. Embedding Lua bytecode into a C program
2. Statically linking the Lua interpreter
3. Creating a custom module loader for embedded modules
4. Compiling everything into a single binary

**Key Concept**: All Lua code is embedded as bytecode, but C extensions require special handling.

## Project Structure

```
your_project/
├── main.lua                 # Entry point (must be first in file list)
├── lib/                     # Your application modules
│   ├── module1.lua
│   └── module2.lua
├── build_standalone.sh      # Main build script
├── build_static_ext.sh      # Build static C extensions (if needed)
└── deps/                    # Temporary directory for dependencies
```

## Dependency Types

### 1. Pure Lua Dependencies

**Examples**: `dkjson`, `lua-cjson` (Lua implementation), custom Lua modules

**Handling**: 
- Copy `.lua` files to a temporary directory
- Add them to the luastatic file list
- luastatic embeds them automatically

**No special handling needed** - works out of the box.

### 2. C Extension Dependencies (Dynamic Loading)

**Examples**: `luasocket` (socket.core.so), `lua-cjson` (C implementation)

**Handling Options**:

#### Option A: Dynamic Loading (Runtime)
- Copy `.so` files alongside the binary
- Use `package.loadlib()` at runtime
- **Pros**: Smaller binary, easier updates
- **Cons**: Requires external files, less portable

#### Option B: Static Linking (Recommended)
- Compile C extension as static library (`.a`)
- Link into the binary
- **Pros**: Fully standalone, single file
- **Cons**: Larger binary, more complex build

## Build Process

### Step 1: Extract and Prepare Dependencies

#### Pure Lua Dependencies

```bash
# Create temporary directory
TEMP_DEPS_DIR="deps"
mkdir -p "$TEMP_DEPS_DIR"

# Find LuaRocks installation directory
DEP_LUA_DIR="$HOME/.luarocks/share/lua/5.3"

# Copy pure Lua modules
if [ -f "$DEP_LUA_DIR/dkjson.lua" ]; then
    cp "$DEP_LUA_DIR/dkjson.lua" "$TEMP_DEPS_DIR/dkjson.lua"
fi

# For modules with subdirectories (e.g., mqtt/)
if [ -d "$DEP_LUA_DIR/mqtt" ]; then
    mkdir -p "$TEMP_DEPS_DIR/mqtt"
    cp -r "$DEP_LUA_DIR/mqtt"/*.lua "$TEMP_DEPS_DIR/mqtt/"
fi
```

**Key Points**:
- Use short, simple names (luastatic embeds with these names)
- Maintain directory structure for modules with submodules
- Copy to a temporary directory to avoid path issues

#### C Extension Dependencies (Static Linking)

```bash
# Download source
luarocks download <package-name>

# Extract source
luarocks unpack <package-name>-<version>.src.rock

# Find source directory
SRC_DIR=$(find /tmp -type d -name "<package-name>-*" | head -1)

# Compile to object files
for c_file in $(find "$SRC_DIR" -name "*.c" | grep -v "windows\|win32"); do
    gcc -c "$c_file" \
        -o "build_static/${basename}.o" \
        -I/usr/include/lua5.3 \
        -fPIC \
        -O2
done

# Create static library
ar rcs "build_static/libextension.a" build_static/*.o
```

**Key Points**:
- Exclude platform-specific files (Windows, etc.)
- Use `-fPIC` for position-independent code
- Create a single `.a` archive file

### Step 2: Build luastatic Command

```bash
# Find Lua static library
LUA_LIB=$(find /usr/lib* -name "liblua5.3.a" | head -1)

# Find Lua headers
LUA_INCLUDE=$(find /usr/include -name "lua.h" | head -1 | xargs dirname)

# Build file list (main.lua MUST be first)
ALL_LUA_FILES=(
    "main.lua"                    # Entry point - MUST be first
    "lib/module1.lua"
    "lib/module2.lua"
    "deps/dkjson.lua"            # Dependencies
    "deps/mqtt/client.lua"
    # ... more files
)

# Build luastatic command
LUASTATIC_CMD="luastatic"
for file in "${ALL_LUA_FILES[@]}"; do
    if [ -f "$file" ]; then
        LUASTATIC_CMD="$LUASTATIC_CMD \"$file\""
    fi
done

# Add static libraries (if any)
if [ -f "build_static/libextension.a" ]; then
    LUASTATIC_CMD="$LUASTATIC_CMD \"build_static/libextension.a\""
fi

# Add Lua library and linker flags
LUASTATIC_CMD="$LUASTATIC_CMD \"$LUA_LIB\" -I\"$LUA_INCLUDE\" -lm -ldl -lreadline"

# Execute
eval "$LUASTATIC_CMD"
```

**Key Points**:
- `main.lua` must be the first file (luastatic uses it as entry point)
- Include all Lua files your program needs
- Add static libraries before the Lua library
- Standard linker flags: `-lm` (math), `-ldl` (dynamic loading), `-lreadline` (optional)

### Step 3: Handle Module Loading

luastatic creates a custom loader that:
- Stores modules in a `lua_bundle` table
- Uses keys like `"module.name"` or `"deps.module"`
- Provides a loader function in `package.loaders` (or `package.searchers`)

**Your code needs to handle module resolution**:

```lua
-- Option 1: Use short names in deps/ directory
-- luastatic will embed "deps.mqtt.client" for "deps/mqtt/client.lua"
local mqtt = require("deps.mqtt.client")  -- Won't work directly

-- Option 2: Create aliases in package.preload
package.preload["mqtt"] = function()
    return require("deps.mqtt.init")  -- Map to embedded name
end

local mqtt = require("mqtt")  -- Now works
```

**Best Practice**: Create a setup function that maps short names to embedded names:

```lua
local function setup_module_aliases()
    -- Map short names to luastatic-embedded names
    package.preload["mqtt"] = function()
        return require("deps.mqtt.init")
    end
    
    package.preload["dkjson"] = function()
        return require("deps.dkjson")
    end
    
    -- For C extensions (statically linked)
    if package.loaded["socket.core"] then
        -- Already loaded
    else
        -- Try to load statically linked module
        -- (implementation depends on your setup)
    end
end
```

## Scripts and Logic

### Complete Build Script Template

```bash
#!/bin/bash
# build_standalone.sh - Complete standalone build script

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

OUTPUT_NAME="your_program"
LUA_VERSION="5.3"
TEMP_DEPS_DIR="deps"

# Clean previous build
rm -rf "$TEMP_DEPS_DIR" "$OUTPUT_NAME" *.luastatic.c

# Find Lua static library and headers
LUA_LIB=$(find /usr/lib* -name "liblua${LUA_VERSION}.a" 2>/dev/null | head -1)
LUA_INCLUDE=$(find /usr/include -name "lua.h" 2>/dev/null | head -1 | xargs dirname)

if [ ! -f "$LUA_LIB" ] || [ ! -d "$LUA_INCLUDE" ]; then
    echo "❌ Error: Lua static library or headers not found"
    exit 1
fi

# Step 1: Extract pure Lua dependencies
echo "Extracting dependencies..."
mkdir -p "$TEMP_DEPS_DIR"
DEP_LUA_DIR="$HOME/.luarocks/share/lua/${LUA_VERSION}"

# Copy dependencies with short names
if [ -f "$DEP_LUA_DIR/dkjson.lua" ]; then
    cp "$DEP_LUA_DIR/dkjson.lua" "$TEMP_DEPS_DIR/dkjson.lua"
fi

# Copy module directories
if [ -d "$DEP_LUA_DIR/mqtt" ]; then
    mkdir -p "$TEMP_DEPS_DIR/mqtt"
    cp -r "$DEP_LUA_DIR/mqtt"/*.lua "$TEMP_DEPS_DIR/mqtt/"
fi

# Step 2: Build file list (main.lua MUST be first)
ALL_LUA_FILES=(
    "main.lua"  # Entry point - MUST be first
    "lib/module1.lua"
    "lib/module2.lua"
)

# Add dependencies
if [ -f "$TEMP_DEPS_DIR/dkjson.lua" ]; then
    ALL_LUA_FILES+=("$TEMP_DEPS_DIR/dkjson.lua")
fi

if [ -d "$TEMP_DEPS_DIR/mqtt" ]; then
    for f in "$TEMP_DEPS_DIR/mqtt"/*.lua; do
        [ -f "$f" ] && ALL_LUA_FILES+=("$f")
    done
fi

# Step 3: Check for static C extensions
STATIC_LIBS=()
if [ -f "build_static/libsocket_core.a" ]; then
    STATIC_LIBS+=("build_static/libsocket_core.a")
fi

# Step 4: Build luastatic command
LUASTATIC_CMD="luastatic"
for file in "${ALL_LUA_FILES[@]}"; do
    [ -f "$file" ] && LUASTATIC_CMD="$LUASTATIC_CMD \"$file\""
done

# Add static libraries
for lib in "${STATIC_LIBS[@]}"; do
    LUASTATIC_CMD="$LUASTATIC_CMD \"$lib\""
done

# Add Lua library and flags
LUASTATIC_CMD="$LUASTATIC_CMD \"$LUA_LIB\" -I\"$LUA_INCLUDE\" -lm -ldl -lreadline"

# Step 5: Execute build
echo "Building standalone binary..."
eval "$LUASTATIC_CMD" 2>&1 || true

# Step 6: Rename binary (luastatic names it after first file)
if [ -f "main" ]; then
    mv "main" "$OUTPUT_NAME"
fi

# Step 7: Cleanup
rm -rf "$TEMP_DEPS_DIR" *.luastatic.c

# Step 8: Verify
if [ -f "$OUTPUT_NAME" ]; then
    echo "✓ Binary created: $OUTPUT_NAME"
    echo "  Size: $(du -h "$OUTPUT_NAME" | cut -f1)"
    ldd "$OUTPUT_NAME" | head -5
else
    echo "❌ Build failed"
    exit 1
fi
```

### Static C Extension Build Script Template

```bash
#!/bin/bash
# build_static_extension.sh - Build C extension as static library

set -e

PACKAGE_NAME="luasocket"  # Change this
LUA_VERSION="5.3"
BUILD_DIR="build_static"
STATIC_LIB="libsocket_core.a"

# Find Lua headers
LUA_INCLUDE=$(find /usr/include -name "lua.h" 2>/dev/null | head -1 | xargs dirname)

# Download and extract source
cd /tmp
luarocks download "$PACKAGE_NAME" 2>&1
luarocks unpack "${PACKAGE_NAME}"*.src.rock 2>&1

SRC_DIR=$(find /tmp -type d -name "${PACKAGE_NAME}-*" | head -1)
cd "$SRC_DIR"

# Find C source files (exclude platform-specific)
C_FILES=$(find . -name "*.c" | grep -v "windows\|win32\|wsocket" | sort)

# Create build directory
cd "$SCRIPT_DIR"
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# Compile each C file
OBJECT_FILES=()
for c_file in $C_FILES; do
    obj_file="$BUILD_DIR/$(basename "$c_file" .c).o"
    gcc -c "$SRC_DIR/$c_file" \
        -o "$obj_file" \
        -I"$LUA_INCLUDE" \
        -fPIC \
        -O2 \
        -Wall
    OBJECT_FILES+=("$obj_file")
done

# Create static library
ar rcs "$BUILD_DIR/$STATIC_LIB" "${OBJECT_FILES[@]}"

echo "✓ Static library created: $BUILD_DIR/$STATIC_LIB"
```

## Dependency Extraction Logic

### Algorithm for Pure Lua Dependencies

```bash
function extract_lua_dependencies() {
    local deps_dir="deps"
    local luarocks_dir="$HOME/.luarocks/share/lua/5.3"
    
    # Single-file modules
    for module in dkjson lpeg; do
        if [ -f "$luarocks_dir/${module}.lua" ]; then
            cp "$luarocks_dir/${module}.lua" "$deps_dir/${module}.lua"
        fi
    done
    
    # Multi-file modules (directories)
    for module_dir in mqtt luasocket; do
        if [ -d "$luarocks_dir/${module_dir}" ]; then
            mkdir -p "$deps_dir/${module_dir}"
            cp -r "$luarocks_dir/${module_dir}"/*.lua "$deps_dir/${module_dir}/"
        fi
    done
}
```

### Algorithm for C Extension Dependencies

```bash
function build_static_extension() {
    local package_name=$1
    local build_dir="build_static"
    
    # 1. Download source
    luarocks download "$package_name"
    
    # 2. Extract source
    luarocks unpack "${package_name}"*.src.rock
    
    # 3. Find source directory
    local src_dir=$(find /tmp -type d -name "${package_name}-*" | head -1)
    
    # 4. Find C files (exclude platform-specific)
    local c_files=$(find "$src_dir" -name "*.c" | \
        grep -v -E "(windows|win32|wsocket|\.win\.)" | \
        sort)
    
    # 5. Compile to object files
    local objects=()
    for c_file in $c_files; do
        local obj="$build_dir/$(basename "$c_file" .c).o"
        gcc -c "$c_file" -o "$obj" \
            -I/usr/include/lua5.3 \
            -fPIC -O2
        objects+=("$obj")
    done
    
    # 6. Create static library
    ar rcs "$build_dir/lib${package_name}_core.a" "${objects[@]}"
}
```

### Module Resolution Logic

```lua
-- In your main.lua, before any require() calls:

local function setup_module_aliases()
    -- Map short names to luastatic-embedded names
    -- luastatic embeds "deps.mqtt.init" for "deps/mqtt/init.lua"
    
    local aliases = {
        ["mqtt"] = "deps.mqtt.init",
        ["dkjson"] = "deps.dkjson",
        -- Add more as needed
    }
    
    for short_name, embedded_name in pairs(aliases) do
        package.preload[short_name] = function()
            return require(embedded_name)
        end
    end
    
    -- For statically linked C extensions
    -- Try to initialize if available
    if package.loaded["socket.core"] == nil then
        -- Check if statically linked
        -- (implementation depends on your setup)
    end
end

-- Call before any require() statements
setup_module_aliases()
```

## Best Practices

### 1. File Organization

- **Entry point**: Always name it `main.lua` and put it first in the file list
- **Dependencies**: Use a `deps/` directory with short, simple names
- **Application code**: Keep in `lib/` or similar structure

### 2. Module Naming

- Use short names in `deps/` (luastatic will embed as `deps.name`)
- Create aliases in `package.preload` for convenience
- Document which modules are embedded vs dynamically loaded

### 3. C Extensions

- **Prefer static linking** for maximum portability
- **Document** which extensions are statically vs dynamically linked
- **Test** both scenarios if supporting both

### 4. Build Process

- **Clean** temporary directories before building
- **Verify** all dependencies are found before building
- **Test** the binary on a clean system (no Lua installed)

### 5. Error Handling

- Check for missing dependencies before building
- Provide helpful error messages
- Fall back gracefully (dynamic loading if static fails)

## Troubleshooting

### Issue: Module not found

**Symptoms**: `module 'X' not found`

**Solutions**:
1. Check if module is in the file list passed to luastatic
2. Verify module name matches embedded name (`deps.X` not `X`)
3. Create alias in `package.preload`

### Issue: C extension not working

**Symptoms**: `socket.connect not available`

**Solutions**:
1. Check if statically linked: `nm binary | grep luaopen_socket_core`
2. Verify `.so` file exists if using dynamic loading
3. Check module initialization code

### Issue: Binary too large

**Solutions**:
1. Use dynamic loading for large C extensions
2. Strip debug symbols: `strip binary`
3. Use `-Os` optimization flag

### Issue: Wrong entry point

**Symptoms**: Binary doesn't start or runs wrong code

**Solutions**:
1. Ensure `main.lua` is first in file list
2. Check that `main.lua` contains executable code (not just module definition)

## Example: Complete Workflow

```bash
# 1. Install prerequisites
sudo apt-get install liblua5.3-dev gcc luarocks
luarocks install luastatic

# 2. Build static C extension (if needed)
./build_static_socket.sh

# 3. Build standalone binary
./build_standalone.sh

# 4. Test on clean system
scp bedroom_presence_monitor user@remote:/tmp/
ssh user@remote /tmp/bedroom_presence_monitor --broker test --port 1234

# 5. Verify dependencies
ldd bedroom_presence_monitor  # Should only show system libs
```

## Conclusion

Creating bundled Lua programs with luastatic requires:
1. **Proper dependency extraction** (pure Lua vs C extensions)
2. **Correct file ordering** (main.lua first)
3. **Module resolution setup** (aliases for embedded modules)
4. **Static linking for C extensions** (for full portability)

Following this guide will result in a fully standalone, portable Lua application.

