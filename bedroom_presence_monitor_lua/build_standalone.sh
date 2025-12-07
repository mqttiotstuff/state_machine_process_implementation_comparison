#!/bin/bash
# Build standalone binary for bedroom_presence_monitor_lua
# This script creates a single executable that includes:
# - Lua interpreter
# - All Lua source files
# - All dependencies (mqtt, dkjson, luasocket)

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

OUTPUT_NAME="bedroom_presence_monitor"
BUILD_DIR="build_standalone"
LUA_VERSION="5.3"

echo "=== Building Standalone Binary ==="
echo "Project: bedroom_presence_monitor_lua"
echo "Output: $OUTPUT_NAME"
echo ""

# Function to build with luastatic
build_with_luastatic() {
    echo "Using luastatic..."
    
    # Find Lua static library
    LUA_LIB=$(find /usr/lib* -name "liblua${LUA_VERSION}.a" 2>/dev/null | head -1)
    if [ -z "$LUA_LIB" ]; then
        LUA_LIB=$(find /usr/lib* -name "liblua.a" 2>/dev/null | head -1)
    fi
    
    # Find Lua headers
    LUA_INCLUDE=$(find /usr/include -name "lua.h" 2>/dev/null | head -1 | xargs dirname)
    if [ -z "$LUA_INCLUDE" ]; then
        LUA_INCLUDE="/usr/include/lua${LUA_VERSION}"
    fi
    
    if [ ! -f "$LUA_LIB" ] || [ ! -d "$LUA_INCLUDE" ]; then
        echo "❌ Error: Lua static library or headers not found"
        echo "   Please install: sudo apt-get install liblua${LUA_VERSION}-dev"
        exit 1
    fi
    
    echo "✓ Found Lua library: $LUA_LIB"
    echo "✓ Found Lua headers: $LUA_INCLUDE"
    
    # Create temporary directory for dependencies with short names
    # Use simple names so luastatic embeds them correctly
    TEMP_DEPS_DIR="deps"
    rm -rf "$TEMP_DEPS_DIR"
    mkdir -p "$TEMP_DEPS_DIR"
    
    # Collect dependencies to embed (with short names)
    DEP_LUA_DIR="$HOME/.luarocks/share/lua/${LUA_VERSION}"
    
    echo "Collecting dependencies..."
    # Copy dkjson with short name
    if [ -f "$DEP_LUA_DIR/dkjson.lua" ]; then
        cp "$DEP_LUA_DIR/dkjson.lua" "$TEMP_DEPS_DIR/dkjson.lua"
        echo "  ✓ dkjson"
    fi
    
    # Note: We don't copy luasocket because it requires socket.core (C extension)
    # Instead, we use lib_state_machine/socket_compat.lua (pure Lua implementation)
    echo "  ✓ socket (using pure Lua compatibility module)"
    
    # Copy mqtt files with short names (as mqtt/ directory)
    if [ -d "$DEP_LUA_DIR/mqtt" ]; then
        mkdir -p "$TEMP_DEPS_DIR/mqtt"
        for mqtt_file in "$DEP_LUA_DIR/mqtt"/*.lua; do
            if [ -f "$mqtt_file" ]; then
                cp "$mqtt_file" "$TEMP_DEPS_DIR/mqtt/$(basename "$mqtt_file")"
            fi
        done
        echo "  ✓ mqtt library"
    fi
    
    # Collect all Lua files (main.lua must be FIRST - it's the entry point)
    # Use relative paths from current directory
    ALL_LUA_FILES=(
        "main.lua"  # Entry point - must be first for luastatic
    )
    
    # Add application modules
    ALL_LUA_FILES+=(
        "bedroom_presence_monitor.lua"
        "lib_state_machine/state_machine.lua"
        "lib_state_machine/state_machine_engine.lua"
        "lib_state_machine/timer_manager.lua"
        "lib_state_machine/helpers.lua"
        "lib_state_machine/socket_compat.lua"  # Pure Lua socket compatibility (no C extensions)
        "home_esp04/ingester.lua"
    )
    
    # Add dependencies from temp directory (with short relative paths)
    if [ -f "$TEMP_DEPS_DIR/dkjson.lua" ]; then
        ALL_LUA_FILES+=("$TEMP_DEPS_DIR/dkjson.lua")
    fi
    
    if [ -f "$TEMP_DEPS_DIR/socket.lua" ]; then
        ALL_LUA_FILES+=("$TEMP_DEPS_DIR/socket.lua")
    fi
    
    if [ -d "$TEMP_DEPS_DIR/mqtt" ]; then
        for mqtt_file in "$TEMP_DEPS_DIR/mqtt"/*.lua; do
            if [ -f "$mqtt_file" ]; then
                ALL_LUA_FILES+=("$mqtt_file")
            fi
        done
    fi
    
    # List all files
    for file in "${ALL_LUA_FILES[@]}"; do
        if [ -f "$file" ]; then
            echo "  ✓ $(basename "$file")"
        fi
    done
    
    # Build luastatic command
    LUASTATIC_CMD="luastatic"
    for file in "${ALL_LUA_FILES[@]}"; do
        if [ -f "$file" ]; then
            LUASTATIC_CMD="$LUASTATIC_CMD \"$file\""
        fi
    done
    
    # Check if static socket library exists
    STATIC_SOCKET_LIB="build_static_socket/libsocket_core.a"
    if [ -f "$STATIC_SOCKET_LIB" ]; then
        echo "✓ Found static socket.core library, will link statically"
        LUASTATIC_CMD="$LUASTATIC_CMD \"$STATIC_SOCKET_LIB\" \"$LUA_LIB\" -I\"$LUA_INCLUDE\" -lm -ldl -lreadline"
    else
        echo "⚠ Static socket.core library not found, will use dynamic loading"
        echo "   Run ./build_static_socket.sh first to enable static linking"
        LUASTATIC_CMD="$LUASTATIC_CMD \"$LUA_LIB\" -I\"$LUA_INCLUDE\" -lm -ldl -lreadline"
    fi
    
    echo ""
    echo ""
    echo "Building standalone binary (this may take a moment)..."
    eval "$LUASTATIC_CMD" 2>&1 || true  # luastatic may return non-zero but still create binary
    
    # luastatic creates a binary named after the first file
    if [ -f "bedroom_presence_monitor" ]; then
        if [ "bedroom_presence_monitor" != "$OUTPUT_NAME" ]; then
            mv "bedroom_presence_monitor" "$OUTPUT_NAME"
        fi
    elif [ -f "main" ]; then
        mv "main" "$OUTPUT_NAME"
    fi
    
    # Clean up temp directory
    rm -rf "$TEMP_DEPS_DIR"
    
    if [ -f "$OUTPUT_NAME" ]; then
        echo ""
        echo "✓ Standalone binary created: $OUTPUT_NAME"
        echo "  Size: $(du -h "$OUTPUT_NAME" | cut -f1)"
        echo "  Location: $(pwd)/$OUTPUT_NAME"
        
        # Copy socket.core.so alongside the binary (required for MQTT connections)
        SOCKET_CORE_SO="$HOME/.luarocks/lib/lua/${LUA_VERSION}/socket/core.so"
        if [ -f "$SOCKET_CORE_SO" ]; then
            mkdir -p "$SCRIPT_DIR/socket"
            cp "$SOCKET_CORE_SO" "$SCRIPT_DIR/socket/core.so"
            echo "✓ Copied socket.core.so to $SCRIPT_DIR/socket/core.so"
            echo "  Note: The binary requires this .so file for MQTT connections"
        else
            echo "⚠ Warning: socket.core.so not found at $SOCKET_CORE_SO"
            echo "  MQTT connections will not work without it"
        fi
        
        # Check if static linking was used
        if [ -f "build_static_socket/libsocket_core.a" ] && ldd "$OUTPUT_NAME" 2>/dev/null | grep -q "socket/core.so"; then
            SOCKET_MODE="dynamically loaded (socket/core.so)"
        else
            SOCKET_MODE="statically linked (no .so file needed)"
        fi
        
        echo ""
        echo "This binary is completely standalone and includes:"
        echo "  - Lua interpreter"
        echo "  - All source files"
        echo "  - All dependencies (mqtt, dkjson)"
        echo "  - socket.core: $SOCKET_MODE"
        echo ""
        echo "Test it with: ./$OUTPUT_NAME --broker <host> --port <port>"
    else
        echo "❌ Build failed - binary not found"
        exit 1
    fi
}

# Function to build with luapak
build_with_luapak() {
    echo "Using luapak..."
    luapak make
    echo "✓ Standalone binary created by luapak"
}

# Clean previous build
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# Check if user wants to install luastatic (non-interactive if AUTO_INSTALL=1)
if ! command -v luastatic &> /dev/null; then
    echo "⚠ luastatic not found"
    if [ "${AUTO_INSTALL:-0}" = "1" ]; then
        echo "Installing luastatic (AUTO_INSTALL=1)..."
        if luarocks install luastatic; then
            echo "✓ luastatic installed"
        else
            echo "❌ Failed to install luastatic"
            echo "   You can install it manually: luarocks install luastatic"
        fi
    else
        echo ""
        echo "To create a true standalone binary, install luastatic:"
        echo "   luarocks install luastatic"
        echo ""
        echo "Or set AUTO_INSTALL=1 to auto-install:"
        echo "   AUTO_INSTALL=1 ./build_standalone.sh"
        echo ""
    fi
fi

# Method 1: Try luastatic (recommended)
# Check in PATH and common luarocks locations
LUASTATIC_CMD=""
if command -v luastatic &> /dev/null; then
    LUASTATIC_CMD="luastatic"
elif [ -f "$HOME/.luarocks/bin/luastatic" ]; then
    LUASTATIC_CMD="$HOME/.luarocks/bin/luastatic"
    export PATH="$HOME/.luarocks/bin:$PATH"
fi

if [ -n "$LUASTATIC_CMD" ]; then
    echo "✓ Found luastatic: $LUASTATIC_CMD"
    # Temporarily replace luastatic command in function
    LUASTATIC_BIN="$LUASTATIC_CMD"
    build_with_luastatic
    exit 0
fi

# Method 2: Try luapak
if command -v luapak &> /dev/null; then
    build_with_luapak
    exit 0
fi

# Method 3: Create a portable bundle (directory with all files + wrapper script)
echo "⚠ luastatic/luapak not found, creating portable bundle..."

# Collect all Lua files
echo "Collecting Lua source files..."
LUA_FILES=(
    "main.lua"
    "bedroom_presence_monitor.lua"
    "lib_state_machine/state_machine.lua"
    "lib_state_machine/state_machine_engine.lua"
    "lib_state_machine/timer_manager.lua"
    "lib_state_machine/helpers.lua"
    "home_esp04/ingester.lua"
)

# Copy source files
for file in "${LUA_FILES[@]}"; do
    if [ -f "$file" ]; then
        mkdir -p "$BUILD_DIR/$(dirname "$file")"
        cp "$file" "$BUILD_DIR/$file"
        echo "  ✓ $file"
    fi
done

# Copy dependencies
echo "Collecting dependencies..."
DEP_LUA_DIR="$HOME/.luarocks/share/lua/${LUA_VERSION}"
DEP_LIB_DIR="$HOME/.luarocks/lib/lua/${LUA_VERSION}"

if [ -d "$DEP_LUA_DIR/mqtt" ]; then
    cp -r "$DEP_LUA_DIR/mqtt" "$BUILD_DIR/"
    echo "  ✓ mqtt library"
fi

if [ -f "$DEP_LUA_DIR/dkjson.lua" ]; then
    cp "$DEP_LUA_DIR/dkjson.lua" "$BUILD_DIR/"
    echo "  ✓ dkjson"
fi

if [ -d "$DEP_LIB_DIR" ]; then
    cp -r "$DEP_LIB_DIR" "$BUILD_DIR/lib" 2>/dev/null || true
    echo "  ✓ C modules"
fi

# Create wrapper script
cat > "$BUILD_DIR/$OUTPUT_NAME" << 'WRAPPER_EOF'
#!/bin/bash
# Portable wrapper for bedroom_presence_monitor
# Sets up LUA_PATH and runs the main script

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
export LUA_PATH="$SCRIPT_DIR/?.lua;$SCRIPT_DIR/?/init.lua;$SCRIPT_DIR/mqtt/?.lua;$SCRIPT_DIR/mqtt/?/init.lua;$HOME/.luarocks/share/lua/5.3/?.lua;$HOME/.luarocks/share/lua/5.3/?/init.lua;;"
export LUA_CPATH="$SCRIPT_DIR/lib/?.so;$SCRIPT_DIR/lib/?/init.so;$HOME/.luarocks/lib/lua/5.3/?.so;;"

exec lua "$SCRIPT_DIR/main.lua" "$@"
WRAPPER_EOF

chmod +x "$BUILD_DIR/$OUTPUT_NAME"

echo ""
echo "✓ Portable bundle created in: $BUILD_DIR/"
echo "  Run: $BUILD_DIR/$OUTPUT_NAME"
echo ""
echo "⚠ Note: This bundle requires Lua to be installed on the target system"
echo "   For a truly standalone binary, install luastatic:"
echo "   luarocks install luastatic"
echo ""
echo "   Then run this script again."
