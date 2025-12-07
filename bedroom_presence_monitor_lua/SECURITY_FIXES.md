# Security Fixes: Password Handling

## Changes Made

### ✅ Fixed: High Severity - Hardcoded Credentials

**Issue**: Password was passed via command line arguments, visible in process lists.

**Solution**: Implemented secure password loading with multiple options.

## New Password Loading Priority

The application now loads passwords in the following order (highest to lowest priority):

1. **`MQTT_PASSWORD` environment variable** (Recommended)
2. **`--password-file` command line option**
3. **`MQTT_PASSWORD_FILE` environment variable** (custom file path)
4. **`.mqtt_password` file** (default location in current directory)
5. **`--password` command line** (deprecated, shows warning)
6. **Default fallback** (shows warning)

## Usage Examples

### Method 1: Environment Variable (Recommended)

```bash
# Set environment variable
export MQTT_PASSWORD="your_password_here"

# Run application
./bedroom_presence_monitor --broker 192.168.4.16 --port 1883 --username sys
```

**Advantages**:
- ✅ Not visible in process list
- ✅ Works with Docker/Kubernetes
- ✅ Easy to manage with secrets

### Method 2: Password File

```bash
# Create password file
echo "your_password_here" > .mqtt_password
chmod 600 .mqtt_password  # Restrict permissions

# Run application
./bedroom_presence_monitor --broker 192.168.4.16 --port 1883 --username sys
```

**Advantages**:
- ✅ Not visible in process list
- ✅ Can be managed by configuration management tools
- ✅ Works in all environments

**Security**: Always set file permissions to `600` (owner read/write only).

### Method 3: Custom Password File Path

```bash
# Set custom file path
export MQTT_PASSWORD_FILE="/secure/path/to/password"

# Run application
./bedroom_presence_monitor --broker 192.168.4.16 --port 1883 --username sys
```

### Method 4: Command Line (Deprecated)

```bash
# Still works, but shows warning
./bedroom_presence_monitor --broker 192.168.4.16 --port 1883 \
    --username sys --password "your_password"
```

**Warning**: This method is **deprecated** because:
- ❌ Password visible in `ps aux`
- ❌ Password visible in `/proc/<pid>/cmdline`
- ❌ Password stored in shell history
- ❌ Password logged in Docker/Kubernetes

## Docker Usage

### With Environment Variable

```bash
docker run --rm \
    -e MQTT_PASSWORD="your_password" \
    bedroom_presence_monitor:latest \
    --broker mqtt-broker.example.com \
    --port 1883 \
    --username sys
```

### With Docker Secrets

```bash
# Create secret
echo "your_password" | docker secret create mqtt_password -

# Use in service
docker service create \
    --secret mqtt_password \
    --env MQTT_PASSWORD_FILE=/run/secrets/mqtt_password \
    bedroom_presence_monitor:latest \
    --broker mqtt-broker.example.com \
    --port 1883 \
    --username sys
```

### With Kubernetes Secrets

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: mqtt-credentials
type: Opaque
stringData:
  password: your_password_here
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bedroom-presence-monitor
spec:
  template:
    spec:
      containers:
      - name: monitor
        image: bedroom_presence_monitor:latest
        env:
        - name: MQTT_PASSWORD
          valueFrom:
            secretKeyRef:
              name: mqtt-credentials
              key: password
        args:
        - "--broker"
        - "mqtt-broker.example.com"
        - "--port"
        - "1883"
        - "--username"
        - "sys"
```

## Security Improvements

### Before

```lua
-- Password from command line (visible in process list)
args.password = arg[i + 1] or "default_password"
```

**Issues**:
- ❌ Visible in `ps aux`
- ❌ Visible in `/proc/<pid>/cmdline`
- ❌ Stored in shell history
- ❌ Logged in container systems

### After

```lua
-- Load from environment variable (secure)
args.password = os.getenv("MQTT_PASSWORD")

-- Or from password file (secure)
if not args.password then
    local file = io.open(".mqtt_password", "r")
    if file then
        args.password = file:read("*line"):match("^%s*(.-)%s*$")
        file:close()
    end
end
```

**Benefits**:
- ✅ Not visible in process list
- ✅ Not in command line history
- ✅ Works with secrets management
- ✅ Docker/Kubernetes friendly

## Additional Security Enhancements

### 1. Password Masking in Logs

```lua
-- Before: Password visible in logs
print("password=" .. args.password)

-- After: Password masked
print("password=***")
```

### 2. File Permissions Check

When using password files, ensure proper permissions:

```bash
chmod 600 .mqtt_password  # Owner read/write only
```

### 3. Git Ignore

Added to `.gitignore`:
```
.mqtt_password
*.password
*.secret
```

## Migration Guide

### For Existing Deployments

1. **Stop using `--password` flag**
   ```bash
   # Old (insecure)
   ./bedroom_presence_monitor --password "secret"
   
   # New (secure)
   export MQTT_PASSWORD="secret"
   ./bedroom_presence_monitor
   ```

2. **Update Docker Compose**
   ```yaml
   # Old
   command: ["--password", "secret"]
   
   # New
   environment:
     - MQTT_PASSWORD=${MQTT_PASSWORD}
   ```

3. **Update Kubernetes Deployments**
   ```yaml
   # Use secrets instead of command line args
   env:
   - name: MQTT_PASSWORD
     valueFrom:
       secretKeyRef:
         name: mqtt-credentials
         key: password
   ```

## Testing

### Test Environment Variable

```bash
export MQTT_PASSWORD="test_password"
./bedroom_presence_monitor --broker test --port 1234 --username test
# Should use password from environment
```

### Test Password File

```bash
echo "test_password" > .mqtt_password
chmod 600 .mqtt_password
./bedroom_presence_monitor --broker test --port 1234 --username test
# Should use password from file
```

### Test Deprecated Method

```bash
./bedroom_presence_monitor --broker test --port 1234 \
    --username test --password "test_password"
# Should show warning but still work
```

## Verification

### Check Password Not in Process List

```bash
# Run application
./bedroom_presence_monitor --broker test --port 1234 &

# Check process list (password should NOT appear)
ps aux | grep bedroom_presence_monitor
# Should NOT show password

# Check command line (password should NOT appear)
cat /proc/$(pgrep bedroom_presence_monitor)/cmdline
# Should NOT show password
```

## Summary

✅ **Fixed**: Password no longer visible in process lists  
✅ **Secure**: Environment variable and file-based options  
✅ **Compatible**: Backward compatible with deprecation warning  
✅ **Production-ready**: Works with Docker, Kubernetes, and secrets management  

**Recommendation**: Use `MQTT_PASSWORD` environment variable for all new deployments.

