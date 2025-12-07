#!/bin/bash
# Build static library for a C extension
# Usage: ./build_static_extension.sh <package-name> [lua-version] [lua-include]

set -e

PACKAGE_NAME="${1:-luasocket}"
LUA_VERSION="${2:-5.3}"
LUA_INCLUDE="${3:-$(find /usr/include -name "lua.h" 2>/dev/null | head -1 | xargs dirname)}"

if [ -z "$LUA_INCLUDE" ]; then
    LUA_INCLUDE="/usr/include/lua${LUA_VERSION}"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUNDLER_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
BUILD_DIR="$BUNDLER_DIR/build_static"
STATIC_LIB="lib${PACKAGE_NAME}_core.a"

echo "=== Building Static Library: $PACKAGE_NAME ==="
echo "Lua version: $LUA_VERSION"
echo "Lua include: $LUA_INCLUDE"
echo ""

# Create build directory
mkdir -p "$BUILD_DIR"

# Download and extract source
cd /tmp
ROCK_FILE="${PACKAGE_NAME}"*.src.rock

if [ ! -f $ROCK_FILE ]; then
    echo "Downloading $PACKAGE_NAME source..."
    luarocks download "$PACKAGE_NAME" 2>&1 || {
        echo "❌ Failed to download $PACKAGE_NAME"
        exit 1
    }
fi

echo "Extracting $PACKAGE_NAME source..."
SRC_DIR=$(find /tmp -maxdepth 1 -type d -name "${PACKAGE_NAME}-*" 2>/dev/null | head -1)

if [ -z "$SRC_DIR" ]; then
    luarocks unpack $ROCK_FILE 2>&1 || {
        echo "❌ Failed to extract $PACKAGE_NAME"
        exit 1
    }
    SRC_DIR=$(find /tmp -maxdepth 1 -type d -name "${PACKAGE_NAME}-*" 2>/dev/null | head -1)
fi

if [ -z "$SRC_DIR" ] || [ ! -d "$SRC_DIR" ]; then
    echo "❌ Failed to find extracted source directory"
    exit 1
fi

echo "✓ Source extracted to: $SRC_DIR"

# Find C source files (exclude platform-specific)
C_FILES=$(find "$SRC_DIR" -name "*.c" | \
    grep -v -E "(windows|win32|wsocket|\.win\.|test)" | \
    sort)

if [ -z "$C_FILES" ]; then
    echo "❌ No C source files found"
    exit 1
fi

echo "✓ Found C source files:"
echo "$C_FILES" | while read f; do echo "  - $(basename "$f")"; done | head -10

# Compile each C file
echo ""
echo "Compiling..."
OBJECT_FILES=()
for c_file in $C_FILES; do
    obj_file="$BUILD_DIR/$(basename "$c_file" .c).o"
    echo "  Compiling: $(basename "$c_file")"
    gcc -c "$c_file" \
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
echo "Creating static library..."
ar rcs "$BUILD_DIR/$STATIC_LIB" "${OBJECT_FILES[@]}"

if [ -f "$BUILD_DIR/$STATIC_LIB" ]; then
    echo "✓ Static library created: $BUILD_DIR/$STATIC_LIB"
    echo "  Size: $(du -h "$BUILD_DIR/$STATIC_LIB" | cut -f1)"
    
    # Show luaopen symbols
    echo ""
    echo "Library symbols (luaopen functions):"
    nm "$BUILD_DIR/$STATIC_LIB" | grep "luaopen" | head -5 || echo "  (no luaopen symbols found)"
    
    return 0
else
    echo "❌ Failed to create static library"
    exit 1
fi

