#!/usr/bin/env lua
-- Simple example main.lua

-- In a real project, you would setup module aliases here
-- For this simple example, we don't need any dependencies

local utils = require("lib.utils")

print("=== Simple Project ===")
print("Application started!")

local result = utils.add(10, 20)
print(string.format("10 + 20 = %d", result))

print("Application complete!")

