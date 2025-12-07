#!/bin/bash
# Build static library for socket.core
# This allows statically linking luasocket into the standalone binary

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

LUA_VERSION="5.3"
BUILD_DIR="build_static_socket"
STATIC_LIB="libsocket_core.a"

# Find Lua headers and library
LUA_INCLUDE=$(find /usr/include -name "lua.h" 2>/dev/null | head -1 | xargs dirname)
if [ -z "$LUA_INCLUDE" ]; then
    LUA_INCLUDE="/usr/include/lua${LUA_VERSION}"
fi

LUA_LIB=$(find /usr/lib* -name "liblua${LUA_VERSION}.a" 2>/dev/null | head -1)
if [ -z "$LUA_LIB" ]; then
    LUA_LIB=$(find /usr/lib* -name "liblua.a" 2>/dev/null | head -1)
fi

if [ ! -d "$LUA_INCLUDE" ] || [ ! -f "$LUA_LIB" ]; then
    echo "❌ Error: Lua headers or static library not found"
    echo "   Please install: sudo apt-get install liblua${LUA_VERSION}-dev"
    exit 1
fi

echo "=== Building Static socket.core Library ==="
echo "Lua headers: $LUA_INCLUDE"
echo "Lua library: $LUA_LIB"
echo ""

# Download and extract luasocket source
echo "Downloading luasocket source..."
cd /tmp
if [ ! -f "luasocket-3.1.0-1.src.rock" ]; then
    luarocks download luasocket 2>&1 || {
        echo "❌ Failed to download luasocket"
        exit 1
    }
fi

echo "Extracting luasocket source..."
rm -rf luasocket-3.1.0-1
luarocks unpack luasocket-3.1.0-1.src.rock 2>&1 || {
    echo "❌ Failed to extract luasocket"
    exit 1
}

LUASOCKET_DIR=$(find /tmp -type d -name "luasocket-3.1.0-1" 2>/dev/null | head -1)
if [ -z "$LUASOCKET_DIR" ]; then
    echo "❌ Failed to find extracted luasocket directory"
    exit 1
fi

cd "$LUASOCKET_DIR"
echo "✓ Extracted to: $LUASOCKET_DIR"

# Find socket source files
# luasocket structure: luasocket-3.1.0-1/luasocket/src/
SOCKET_SRC_DIR=$(find . -type d -name "src" -path "*/luasocket/*" | head -1)
if [ -z "$SOCKET_SRC_DIR" ]; then
    SOCKET_SRC_DIR="luasocket/src"
fi

if [ ! -d "$SOCKET_SRC_DIR" ]; then
    echo "❌ Failed to find socket source directory"
    echo "   Looking for: $SOCKET_SRC_DIR"
    echo "   Directory structure:"
    find . -type d | head -10
    exit 1
fi

echo "✓ Found socket source: $SOCKET_SRC_DIR"

# Find all C source files for socket.core (Linux/Unix only, exclude Windows files)
# socket.core is built from: luasocket.c, usocket.c, timeout.c, buffer.c, io.c, auxiliar.c, except.c, inet.c, tcp.c, udp.c, select.c
# Exclude: wsocket.c (Windows), serial.c (optional)
SOCKET_C_FILES=$(find "$SOCKET_SRC_DIR" -name "*.c" 2>/dev/null | grep -v "wsocket.c" | grep -v "serial.c" | sort)

if [ -z "$SOCKET_C_FILES" ]; then
    echo "❌ Failed to find socket C source files"
    echo "   Looking in: $SOCKET_SRC_DIR"
    find "$SOCKET_SRC_DIR" -type f | head -10
    exit 1
fi

echo "✓ Found socket C files:"
echo "$SOCKET_C_FILES" | while read f; do echo "  - $f"; done

# Create build directory
cd "$SCRIPT_DIR"
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# Compile each C file to object file
echo ""
echo "Compiling socket.core source files..."
OBJECT_FILES=()
for c_file in $SOCKET_C_FILES; do
    obj_file="$BUILD_DIR/$(basename "$c_file" .c).o"
    echo "  Compiling: $(basename "$c_file")"
    gcc -c "$LUASOCKET_DIR/$c_file" \
        -o "$obj_file" \
        -I"$LUA_INCLUDE" \
        -fPIC \
        -O2 \
        -Wall \
        -Wextra \
        2>&1 | grep -v "warning:" || true
    OBJECT_FILES+=("$obj_file")
done

# Create static library
echo ""
echo "Creating static library: $STATIC_LIB"
ar rcs "$BUILD_DIR/$STATIC_LIB" "${OBJECT_FILES[@]}"

if [ -f "$BUILD_DIR/$STATIC_LIB" ]; then
    echo "✓ Static library created: $BUILD_DIR/$STATIC_LIB"
    echo "  Size: $(du -h "$BUILD_DIR/$STATIC_LIB" | cut -f1)"
    
    # Show symbols
    echo ""
    echo "Library symbols:"
    nm "$BUILD_DIR/$STATIC_LIB" | grep "luaopen" | head -5
    
    echo ""
    echo "✓ Static socket.core library ready!"
    echo "  Location: $BUILD_DIR/$STATIC_LIB"
    echo ""
    echo "Next step: Update build_standalone.sh to link this library"
else
    echo "❌ Failed to create static library"
    exit 1
fi

