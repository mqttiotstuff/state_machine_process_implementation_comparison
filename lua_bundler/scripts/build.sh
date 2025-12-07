#!/bin/bash
# Main build script for Lua Bundler
# Creates standalone binary from Lua project

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUNDLER_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$BUNDLER_DIR"

# Load configuration
CONFIG_FILE="${CONFIG_FILE:-config.sh}"
if [ ! -f "$CONFIG_FILE" ]; then
    echo "❌ Error: Configuration file not found: $CONFIG_FILE"
    echo "   Copy config.sh.example to config.sh and edit it"
    exit 1
fi

source "$CONFIG_FILE"

# Set defaults
BUILD_STATIC_EXTENSIONS="${BUILD_STATIC_EXTENSIONS:-true}"
CLEAN_AFTER_BUILD="${CLEAN_AFTER_BUILD:-true}"
OPTIMIZATION="${OPTIMIZATION:--Os}"
STRIP_BINARY="${STRIP_BINARY:-false}"

echo "=== Lua Bundler - Building Standalone Binary ==="
echo "Project: $PROJECT_NAME"
echo "Lua Version: $LUA_VERSION"
echo ""

# Change to output directory for relative paths
cd "$OUTPUT_DIR" || {
    echo "❌ Error: Output directory not found: $OUTPUT_DIR"
    exit 1
}

# Find Lua static library
LUA_LIB="${LUA_LIB:-$(find /usr/lib* -name "liblua${LUA_VERSION}.a" 2>/dev/null | head -1)}"
if [ -z "$LUA_LIB" ]; then
    LUA_LIB=$(find /usr/lib* -name "liblua.a" 2>/dev/null | head -1)
fi

# Find Lua headers
LUA_INCLUDE="${LUA_INCLUDE:-$(find /usr/include -name "lua.h" 2>/dev/null | head -1 | xargs dirname)}"
if [ -z "$LUA_INCLUDE" ]; then
    LUA_INCLUDE="/usr/include/lua${LUA_VERSION}"
fi

if [ ! -f "$LUA_LIB" ] || [ ! -d "$LUA_INCLUDE" ]; then
    echo "❌ Error: Lua static library or headers not found"
    echo "   LUA_LIB: $LUA_LIB"
    echo "   LUA_INCLUDE: $LUA_INCLUDE"
    echo "   Please install: sudo apt-get install liblua${LUA_VERSION}-dev"
    exit 1
fi

echo "✓ Found Lua library: $LUA_LIB"
echo "✓ Found Lua headers: $LUA_INCLUDE"
echo ""

# Step 1: Extract dependencies
echo "=== Step 1: Extracting Dependencies ==="
TEMP_DEPS_DIR=".lua_bundler_deps"
rm -rf "$TEMP_DEPS_DIR"
mkdir -p "$TEMP_DEPS_DIR"

DEP_LUA_DIR="$HOME/.luarocks/share/lua/${LUA_VERSION}"

for dep in "${LUA_DEPS[@]}"; do
    if [ -f "$DEP_LUA_DIR/${dep}.lua" ]; then
        cp "$DEP_LUA_DIR/${dep}.lua" "$TEMP_DEPS_DIR/${dep}.lua"
        echo "  ✓ $dep"
    elif [ -d "$DEP_LUA_DIR/${dep}" ]; then
        mkdir -p "$TEMP_DEPS_DIR/${dep}"
        cp -r "$DEP_LUA_DIR/${dep}"/*.lua "$TEMP_DEPS_DIR/${dep}/" 2>/dev/null || true
        echo "  ✓ $dep (directory)"
    else
        echo "  ⚠ $dep not found (skipping)"
    fi
done

# Step 2: Build static C extensions
STATIC_LIBS=()
if [ "$BUILD_STATIC_EXTENSIONS" = "true" ] && [ ${#C_EXT_DEPS[@]} -gt 0 ]; then
    echo ""
    echo "=== Step 2: Building Static C Extensions ==="
    for ext in "${C_EXT_DEPS[@]}"; do
        echo "Building $ext..."
        if "$BUNDLER_DIR/scripts/build_static_extension.sh" "$ext" "$LUA_VERSION" "$LUA_INCLUDE"; then
            STATIC_LIB="$BUNDLER_DIR/build_static/lib${ext}_core.a"
            if [ -f "$STATIC_LIB" ]; then
                STATIC_LIBS+=("$STATIC_LIB")
                echo "  ✓ $ext (static library created)"
            fi
        else
            echo "  ⚠ $ext (build failed, will try dynamic loading)"
        fi
    done
fi

# Step 3: Build file list
echo ""
echo "=== Step 3: Building File List ==="
ALL_LUA_FILES=()

# Main file MUST be first
if [ -f "$MAIN_FILE" ]; then
    ALL_LUA_FILES+=("$MAIN_FILE")
    echo "  ✓ $MAIN_FILE (entry point)"
else
    echo "❌ Error: Main file not found: $MAIN_FILE"
    exit 1
fi

# Application files
for file in "${APP_FILES[@]}"; do
    if [ -f "$file" ]; then
        ALL_LUA_FILES+=("$file")
        echo "  ✓ $file"
    else
        echo "  ⚠ $file (not found, skipping)"
    fi
done

# Dependencies
for file in "$TEMP_DEPS_DIR"/*.lua; do
    [ -f "$file" ] && ALL_LUA_FILES+=("$file")
done

for dir in "$TEMP_DEPS_DIR"/*/; do
    if [ -d "$dir" ]; then
        for file in "$dir"*.lua; do
            [ -f "$file" ] && ALL_LUA_FILES+=("$file")
        done
    fi
done

# Step 4: Build luastatic command
echo ""
echo "=== Step 4: Building Binary ==="
LUASTATIC_CMD="luastatic"

for file in "${ALL_LUA_FILES[@]}"; do
    LUASTATIC_CMD="$LUASTATIC_CMD \"$file\""
done

# Add static libraries
for lib in "${STATIC_LIBS[@]}"; do
    LUASTATIC_CMD="$LUASTATIC_CMD \"$lib\""
done

# Add Lua library and flags
LUASTATIC_CMD="$LUASTATIC_CMD \"$LUA_LIB\" -I\"$LUA_INCLUDE\" -lm -ldl -lreadline"

# Add optimization
if [ -n "$OPTIMIZATION" ]; then
    LUASTATIC_CMD="$LUASTATIC_CMD $OPTIMIZATION"
fi

# Add extra flags
if [ -n "$EXTRA_LDFLAGS" ]; then
    LUASTATIC_CMD="$LUASTATIC_CMD $EXTRA_LDFLAGS"
fi

if [ -n "$EXTRA_CFLAGS" ]; then
    LUASTATIC_CMD="$LUASTATIC_CMD $EXTRA_CFLAGS"
fi

echo "Running luastatic..."
eval "$LUASTATIC_CMD" 2>&1 || true

# Step 5: Rename binary
BINARY_NAME=$(basename "$MAIN_FILE" .lua)
if [ -f "$BINARY_NAME" ]; then
    mv "$BINARY_NAME" "$PROJECT_NAME"
elif [ -f "main" ]; then
    mv "main" "$PROJECT_NAME"
fi

# Step 6: Strip binary
if [ "$STRIP_BINARY" = "true" ] && [ -f "$PROJECT_NAME" ]; then
    strip "$PROJECT_NAME"
    echo "  ✓ Binary stripped"
fi

# Step 7: Cleanup
if [ "$CLEAN_AFTER_BUILD" = "true" ]; then
    rm -rf "$TEMP_DEPS_DIR" *.luastatic.c
fi

# Step 8: Verify
if [ -f "$PROJECT_NAME" ]; then
    echo ""
    echo "✓ Standalone binary created: $PROJECT_NAME"
    echo "  Size: $(du -h "$PROJECT_NAME" | cut -f1)"
    echo "  Location: $(pwd)/$PROJECT_NAME"
    echo ""
    echo "Dependencies:"
    ldd "$PROJECT_NAME" 2>/dev/null | grep -v "linux-vdso\|ld-linux" | head -5 || echo "  (static binary)"
    echo ""
    echo "Test with: ./$PROJECT_NAME"
else
    echo "❌ Build failed - binary not found"
    exit 1
fi

