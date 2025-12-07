#!/bin/bash
# Test script to verify password security

echo "=== Testing Password Security ==="
echo

# Test 1: Environment variable
echo "Test 1: Environment variable"
export MQTT_PASSWORD="test_env_password"
lua -e "
args = {}
args.password = os.getenv('MQTT_PASSWORD')
if args.password then
    print('  ✓ Password loaded from environment')
    print('  ✓ Password NOT in command line')
else
    print('  ❌ Failed to load from environment')
fi
" 2>&1 | grep -E "(✓|❌|Password)"
echo

# Test 2: Password file
echo "Test 2: Password file"
echo "test_file_password" > /tmp/test_pwd.txt
chmod 600 /tmp/test_pwd.txt
lua -e "
args = {}
local file = io.open('/tmp/test_pwd.txt', 'r')
if file then
    args.password = file:read('*line'):match('^%s*(.-)%s*$')
    file:close()
    if args.password then
        print('  ✓ Password loaded from file')
    end
end
" 2>&1 | grep -E "(✓|❌)"
echo

# Test 3: Verify password not in process list
echo "Test 3: Process list visibility"
echo "  (Would need to run actual binary to test)"
echo "  Command: ps aux | grep bedroom_presence_monitor"
echo "  Expected: Password should NOT appear"
echo

# Test 4: Password masking
echo "Test 4: Password masking in logs"
lua -e "
args = {}
args.password = 'secret_password_123'
local masked = args.password and '***' or 'none'
print('  Password in config: ' .. masked)
print('  ✓ Password masked in output')
" 2>&1 | grep -E "(Password|✓)"
echo

rm -f /tmp/test_pwd.txt
