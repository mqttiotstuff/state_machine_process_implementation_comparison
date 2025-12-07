#!/bin/bash
# Run script for Lua implementation
# Sets up Lua path and runs the main script

export LUA_PATH="/home/use/.luarocks/share/lua/5.3/?.lua;/home/use/.luarocks/share/lua/5.3/?/init.lua;./?.lua;./?/init.lua;;"
export LUA_CPATH="/home/use/.luarocks/lib/lua/5.3/?.so;;"

cd "$(dirname "$0")"
lua main.lua "$@"

