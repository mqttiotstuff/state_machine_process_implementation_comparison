# Lua Bundler - Standalone Binary Builder for Lua Projects

A reusable toolkit for creating standalone, portable Lua executables using `luastatic`. This bundle can be easily integrated into any Lua project to produce single-file binaries with all dependencies embedded.

## Quick Start

```bash
# 1. Copy bundler to your project
cp -r lua_bundler/ your_project/

# 2. Configure
cd your_project/lua_bundler
cp config.sh.example config.sh
# Edit config.sh with your project details

# 3. Build
./scripts/build.sh
```

## Features

✅ **Fully Standalone**: Single binary with all Lua code embedded  
✅ **C Extension Support**: Static linking for maximum portability  
✅ **Easy Configuration**: Simple config file  
✅ **Reusable**: Works with any Lua project  
✅ **Well Documented**: Clear documentation for humans and AI  

## Directory Structure

```
lua_bundler/
├── README.md                    # This file
├── config.sh.example           # Configuration template
├── scripts/
│   ├── build.sh                # Main build script
│   ├── build_static_extension.sh  # Build C extensions
│   └── extract_deps.sh        # Extract dependencies
├── templates/
│   ├── setup_modules.lua       # Module resolution helper
│   └── main_template.lua       # Example main.lua
└── examples/
    └── simple_project/         # Example project
```

## Prerequisites

### System Requirements

- Linux (x86-64, ARM, etc.)
- GCC compiler
- Lua development libraries
- LuaRocks

### Installation

```bash
# Install Lua development libraries
sudo apt-get install liblua5.3-dev gcc make luarocks

# Install luastatic
luarocks install luastatic
```

### Verification

```bash
# Check Lua static library
find /usr/lib* -name "liblua*.a"

# Check Lua headers
find /usr/include -name "lua.h"

# Check luastatic
which luastatic || luarocks install luastatic
```

## Configuration

### Step 1: Copy Configuration Template

```bash
cp config.sh.example config.sh
```

### Step 2: Edit Configuration

Edit `config.sh` with your project details:

```bash
# Project Configuration
PROJECT_NAME="my_lua_app"           # Output binary name
LUA_VERSION="5.3"                   # Lua version
MAIN_FILE="../main.lua"             # Entry point (relative to bundler dir)
OUTPUT_DIR="../"                    # Where to place binary

# Application Files (relative to OUTPUT_DIR)
APP_FILES=(
    "lib/module1.lua"
    "lib/module2.lua"
)

# Pure Lua Dependencies (from LuaRocks)
LUA_DEPS=(
    "dkjson"
    "mqtt"
)

# C Extension Dependencies (for static linking)
C_EXT_DEPS=(
    "luasocket"  # Will be compiled as static library
)

# Build Options
BUILD_STATIC_EXTENSIONS=true        # Build C extensions statically
CLEAN_AFTER_BUILD=true              # Remove temporary files
```

## Usage

### Basic Build

```bash
cd lua_bundler
./scripts/build.sh
```

This will:
1. Extract all dependencies
2. Build static C extensions (if any)
3. Create standalone binary
4. Place it in the configured output directory

### Build with Static C Extensions

```bash
# First, build static extensions
./scripts/build_static_extension.sh luasocket

# Then build the binary
./scripts/build.sh
```

### Custom Configuration

```bash
# Use custom config file
CONFIG_FILE=my_config.sh ./scripts/build.sh
```

## How It Works

### 1. Dependency Extraction

The bundler automatically:
- Finds dependencies in `~/.luarocks/share/lua/5.3/`
- Copies them to a temporary `deps/` directory
- Maintains proper directory structure
- Uses short names for luastatic embedding

### 2. Static C Extension Building

For C extensions:
- Downloads source via LuaRocks
- Compiles to object files
- Creates static library (`.a` file)
- Links into final binary

### 3. Binary Creation

- Embeds all Lua files as bytecode
- Links Lua interpreter statically
- Links C extensions statically (if configured)
- Creates single executable

### 4. Module Resolution

The bundler provides a helper (`templates/setup_modules.lua`) that:
- Maps short module names to embedded names
- Handles both static and dynamic C extensions
- Works transparently with your code

## Integration into Your Project

### Step 1: Copy Bundler

```bash
cp -r /path/to/lua_bundler your_project/
```

### Step 2: Configure

```bash
cd your_project/lua_bundler
cp config.sh.example config.sh
# Edit config.sh
```

### Step 3: Add Module Setup to Your Code

In your `main.lua`, add at the very beginning:

```lua
-- Load module resolution helper
local setup_modules = require("lua_bundler.templates.setup_modules")

-- Setup module aliases (before any require() calls)
setup_modules.setup_aliases({
    ["mqtt"] = "deps.mqtt.init",
    ["dkjson"] = "deps.dkjson",
    -- Add your module mappings here
})

-- Now your code can use require() normally
local mqtt = require("mqtt")
local json = require("dkjson")
```

### Step 4: Build

```bash
cd lua_bundler
./scripts/build.sh
```

## Examples

### Example 1: Simple Project

See `examples/simple_project/` for a minimal example.

### Example 2: Project with C Extensions

```bash
# config.sh
C_EXT_DEPS=("luasocket")

# Build
./scripts/build_static_extension.sh luasocket
./scripts/build.sh
```

### Example 3: Multiple Projects

```bash
# Project A
cd project_a/lua_bundler
./scripts/build.sh

# Project B
cd project_b/lua_bundler
./scripts/build.sh
```

## Advanced Usage

### Custom Build Flags

Edit `scripts/build.sh` to add custom compiler flags:

```bash
# In build.sh, find the luastatic command
LUASTATIC_CMD="$LUASTATIC_CMD -Os -s"  # Optimize and strip
```

### Conditional Building

```bash
# Build only if source changed
if [ "main.lua" -nt "binary" ]; then
    ./scripts/build.sh
fi
```

### Cross-Compilation

```bash
# Set custom compiler
export CC="arm-linux-gnueabihf-gcc"
export LUA_LIB="/path/to/arm/liblua.a"
./scripts/build.sh
```

## Troubleshooting

### Module Not Found

**Problem**: `module 'X' not found`

**Solution**:
1. Check if module is in `LUA_DEPS` in `config.sh`
2. Verify module is installed: `luarocks list`
3. Check module alias in `setup_modules.lua`

### C Extension Not Working

**Problem**: C extension functions not available

**Solution**:
1. Check if extension is in `C_EXT_DEPS`
2. Build static extension: `./scripts/build_static_extension.sh <name>`
3. Verify symbol: `nm binary | grep luaopen_<name>`

### Binary Too Large

**Solution**:
1. Use dynamic loading for large C extensions
2. Strip binary: `strip binary`
3. Use `-Os` optimization flag

### Wrong Entry Point

**Problem**: Binary doesn't start correctly

**Solution**:
1. Verify `MAIN_FILE` in `config.sh` points to your entry point
2. Ensure entry point file is first in file list
3. Check that entry point contains executable code

## File Reference

### `config.sh`

Main configuration file. Defines:
- Project name and paths
- Application files
- Dependencies
- Build options

### `scripts/build.sh`

Main build script. Handles:
- Dependency extraction
- Static extension building
- Binary creation
- Cleanup

### `scripts/build_static_extension.sh`

Builds C extensions as static libraries. Usage:
```bash
./scripts/build_static_extension.sh <package-name>
```

### `templates/setup_modules.lua`

Module resolution helper. Provides:
- Module alias mapping
- C extension initialization
- Transparent require() support

## Best Practices

1. **Keep config.sh in version control** (with `.example` template)
2. **Document your dependencies** in project README
3. **Test on clean systems** before distribution
4. **Use static linking** for maximum portability
5. **Version your binaries** (include version in binary name)

## For AI Assistants

This bundler provides a standardized way to create standalone Lua binaries. Key points:

- **Configuration-driven**: All settings in `config.sh`
- **Modular scripts**: Each script has a single responsibility
- **Template-based**: Module resolution uses templates
- **Reusable**: Copy to any project and configure

When helping users:
1. Check `config.sh` for project-specific settings
2. Use `scripts/build.sh` for standard builds
3. Use `scripts/build_static_extension.sh` for C extensions
4. Refer to `templates/setup_modules.lua` for module resolution

## License

This bundler is provided as-is for use in any project. Modify as needed for your requirements.

## Contributing

To improve this bundler:
1. Test with different project types
2. Document edge cases
3. Add more examples
4. Improve error messages

## Documentation Files

- **[README.md](README.md)**: This file - complete guide
- **[QUICKSTART.md](QUICKSTART.md)**: 5-minute quick start
- **[STATIC_LINKING_C_EXTENSIONS.md](STATIC_LINKING_C_EXTENSIONS.md)**: Detailed guide on static linking C extensions for dependency-free binaries
- **[config.sh.example](config.sh.example)**: Configuration reference

## See Also

- [luastatic documentation](https://github.com/ers35/luastatic)
- [LuaRocks documentation](https://luarocks.org/)
- [Lua C API documentation](https://www.lua.org/manual/5.3/manual.html#4)

