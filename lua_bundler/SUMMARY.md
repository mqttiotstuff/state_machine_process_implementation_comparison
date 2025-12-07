# Lua Bundler - Package Summary

## What is This?

A reusable toolkit for creating standalone, portable Lua executables using `luastatic`. Copy this bundle to any Lua project to produce single-file binaries with all dependencies embedded.

## Package Contents

```
lua_bundler/
├── README.md                    # Comprehensive documentation (391 lines)
├── QUICKSTART.md                # 5-minute quick start guide
├── config.sh.example           # Configuration template
├── .gitignore                  # Git ignore rules
├── scripts/
│   ├── build.sh                # Main build script (5.6KB)
│   └── build_static_extension.sh  # C extension builder (2.9KB)
├── templates/
│   ├── setup_modules.lua       # Module resolution helper
│   └── main_template.lua       # Example main.lua template
└── examples/
    └── simple_project/          # Working example project
        ├── main.lua
        ├── lib/utils.lua
        └── README.md
```

## Key Features

✅ **Configuration-Driven**: Simple `config.sh` file  
✅ **Automatic Dependency Extraction**: Finds and embeds LuaRocks packages  
✅ **C Extension Support**: Static linking for full portability  
✅ **Module Resolution**: Transparent `require()` support  
✅ **Reusable**: Works with any Lua project  
✅ **Well Documented**: Clear docs for humans and AI  

## Usage

1. **Copy** bundler to your project
2. **Configure** `config.sh` with your project details
3. **Build** with `./scripts/build.sh`
4. **Run** your standalone binary

## Documentation

- **README.md**: Complete guide with all details
- **QUICKSTART.md**: Get started in 5 minutes
- **config.sh.example**: Configuration reference
- **examples/**: Working example project

## Requirements

- Linux with GCC
- Lua development libraries (`liblua5.3-dev`)
- LuaRocks
- luastatic (`luarocks install luastatic`)

## License

Use freely in any project. Modify as needed.

## Support

See README.md for:
- Detailed usage instructions
- Troubleshooting guide
- Advanced configuration
- Best practices
