# Simple Project Example

This is a minimal example showing how to use Lua Bundler.

## Project Structure

```
simple_project/
├── main.lua              # Entry point
├── lib/
│   └── utils.lua        # Application module
└── lua_bundler/         # Bundler (copied from parent)
    ├── config.sh        # Configuration
    └── scripts/
        └── build.sh     # Build script
```

## Setup

1. Copy bundler to this directory:
```bash
cp -r ../../lua_bundler .
```

2. Configure:
```bash
cd lua_bundler
cp config.sh.example config.sh
# Edit config.sh:
#   PROJECT_NAME="simple_app"
#   MAIN_FILE="../main.lua"
#   APP_FILES=("../lib/utils.lua")
```

3. Build:
```bash
./scripts/build.sh
```

4. Run:
```bash
../simple_app
```

## Files

- `main.lua`: Simple entry point that uses a utility module
- `lib/utils.lua`: Example application module
- `lua_bundler/config.sh`: Project configuration

This example demonstrates:
- Basic project structure
- Module organization
- Configuration setup
- Building process

