#!/bin/bash
# Run compiled Lua version
cd "$(dirname "$0")"
export LUA_PATH="/home/use/.luarocks/share/lua/5.3/?.lua;/home/use/.luarocks/share/lua/5.3/?/init.lua;./?.lua;./?/init.lua;;"
export LUA_CPATH="/home/use/.luarocks/lib/lua/5.3/?.so;;"
lua compiled/main.luac "$@"

