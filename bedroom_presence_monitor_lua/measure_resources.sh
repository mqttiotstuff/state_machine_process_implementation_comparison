#!/bin/bash
# Measure resource usage for Lua implementations
# Usage: ./measure_resources.sh <version> <pid>
# version: "jit" or "compiled"
# pid: process ID to measure

VERSION=$1
PID=$2

if [ -z "$PID" ]; then
    echo "Usage: $0 <version> <pid>"
    exit 1
fi

echo "=== Resource Measurement: Lua $VERSION ==="
echo "PID: $PID"
echo ""

# Get process info
if [ ! -d "/proc/$PID" ]; then
    echo "Process $PID not found"
    exit 1
fi

# Memory info from /proc/pid/status
echo "--- Memory (from /proc/$PID/status) ---"
grep -E "^(VmRSS|VmSize|VmData|VmExe|VmStk|VmHWM):" /proc/$PID/status 2>/dev/null | while read line; do
    key=$(echo "$line" | awk '{print $1}')
    value=$(echo "$line" | awk '{print $2}')
    unit=$(echo "$line" | awk '{print $3}')
    # Convert to MB
    if [ "$unit" = "kB" ]; then
        mb=$(echo "scale=2; $value / 1024" | bc)
        echo "$key: $value $unit ($mb MB)"
    else
        echo "$line"
    fi
done

echo ""
echo "--- Process Info (ps) ---"
ps -p $PID -o pid,ppid,cmd,%mem,%cpu,rss,vsz,etime,thcount 2>/dev/null

echo ""
echo "--- Threads ---"
ls -d /proc/$PID/task/* 2>/dev/null | wc -l | xargs echo "Thread count:"

echo ""
echo "--- File Descriptors ---"
ls /proc/$PID/fd 2>/dev/null | wc -l | xargs echo "FD count:"

echo ""
echo "--- Context Switches ---"
grep -E "^(voluntary_ctxt_switches|nonvoluntary_ctxt_switches):" /proc/$PID/status 2>/dev/null

echo ""
echo "--- Binary/Code Size ---"
if [ "$VERSION" = "compiled" ]; then
    echo "Compiled bytecode:"
    ls -lh compiled/*.luac 2>/dev/null | awk '{print $5, $9}'
else
    echo "Source code size:"
    find . -name "*.lua" -not -path "./compiled/*" -exec ls -lh {} \; | awk '{sum+=$5} END {print "Total:", sum}'
fi

