#!/bin/bash
# Setup script for Lua implementation

echo "Setting up Lua environment for bedroom_presence_monitor..."

# Check if Lua is installed
if ! command -v lua &> /dev/null; then
    echo "Lua is not installed. Installing..."
    if command -v apt-get &> /dev/null; then
        sudo apt-get update
        sudo apt-get install -y lua5.3 lua5.3-dev
    elif command -v yum &> /dev/null; then
        sudo yum install -y lua lua-devel
    else
        echo "Please install Lua manually: https://www.lua.org/download.html"
        exit 1
    fi
fi

# Check if LuaRocks is installed
if ! command -v luarocks &> /dev/null; then
    echo "LuaRocks is not installed. Installing..."
    if command -v apt-get &> /dev/null; then
        sudo apt-get install -y luarocks
    elif command -v yum &> /dev/null; then
        sudo yum install -y luarocks
    else
        echo "Please install LuaRocks manually: https://luarocks.org/"
        exit 1
    fi
fi

# Install dependencies
echo "Installing Lua dependencies..."
luarocks install dkjson
luarocks install luasocket

# Try to install MQTT library (may have different names)
echo "Installing MQTT library..."
if luarocks install mqtt 2>/dev/null; then
    echo "✓ Installed mqtt"
elif luarocks install lua-mqtt 2>/dev/null; then
    echo "✓ Installed lua-mqtt"
    echo "Note: You may need to adjust the require() statement in main.lua"
else
    echo "⚠ Warning: Could not install MQTT library automatically"
    echo "Please install manually: luarocks install mqtt or luarocks install lua-mqtt"
fi

echo ""
echo "✓ Setup complete!"
echo ""
echo "To run:"
echo "  lua main.lua --broker 192.168.4.16 --port 1883"

