# Quick Start Guide

Get started with Lua Bundler in 5 minutes!

## Step 1: Copy Bundler to Your Project

```bash
# From your project directory
cp -r /path/to/lua_bundler .
```

## Step 2: Configure

```bash
cd lua_bundler
cp config.sh.example config.sh
```

Edit `config.sh`:

```bash
PROJECT_NAME="my_app"
MAIN_FILE="../main.lua"
APP_FILES=(
    "../lib/module1.lua"
    "../lib/module2.lua"
)
LUA_DEPS=("dkjson")
```

## Step 3: Setup Module Aliases (in your main.lua)

Add at the very beginning of your `main.lua`:

```lua
local setup_modules = require("lua_bundler.templates.setup_modules")
setup_modules.setup_aliases({
    ["dkjson"] = "deps.dkjson",
    -- Add more as needed
})
```

## Step 4: Build

```bash
cd lua_bundler
./scripts/build.sh
```

## Step 5: Run

```bash
../my_app
```

That's it! You now have a standalone binary.

## Common Configurations

### With C Extensions

```bash
# In config.sh
C_EXT_DEPS=("luasocket")
BUILD_STATIC_EXTENSIONS=true

# Build
./scripts/build_static_extension.sh luasocket
./scripts/build.sh
```

### Multiple Projects

Each project gets its own `lua_bundler/` directory with its own `config.sh`.

## Need Help?

See the full [README.md](README.md) for detailed documentation.

