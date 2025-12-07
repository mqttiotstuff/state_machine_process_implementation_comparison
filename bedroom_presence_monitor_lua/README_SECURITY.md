# Security Guide: Password Handling

## Quick Reference

### ✅ Recommended: Environment Variable

```bash
export MQTT_PASSWORD="your_password"
./bedroom_presence_monitor --broker <host> --port <port> --username <user>
```

### ✅ Alternative: Password File

```bash
echo "your_password" > .mqtt_password
chmod 600 .mqtt_password
./bedroom_presence_monitor --broker <host> --port <port> --username <user>
```

### ⚠️ Deprecated: Command Line (Shows Warning)

```bash
./bedroom_presence_monitor --broker <host> --port <port> \
    --username <user> --password "your_password"
```

**Warning**: Password will be visible in process list!

## Password Loading Priority

The application loads passwords in this order:

1. **`MQTT_PASSWORD` environment variable** ⭐ (Recommended)
2. **`--password-file` command line option**
3. **`MQTT_PASSWORD_FILE` environment variable**
4. **`.mqtt_password` file** (default location)
5. **`--password` command line** (deprecated, shows warning)
6. **Default fallback** (shows warning)

## Security Features

✅ **Password not visible in process list**  
✅ **Password masked in logs** (shows as `***`)  
✅ **Environment variable support** (Docker/Kubernetes friendly)  
✅ **File-based password support**  
✅ **Deprecation warnings** for insecure methods  

## Docker Usage

```bash
docker run --rm \
    -e MQTT_PASSWORD="your_password" \
    bedroom_presence_monitor:latest \
    --broker mqtt-broker.example.com \
    --port 1883 \
    --username sys
```

## Kubernetes Usage

```yaml
env:
- name: MQTT_PASSWORD
  valueFrom:
    secretKeyRef:
      name: mqtt-credentials
      key: password
```

## File Permissions

Always restrict password file permissions:

```bash
chmod 600 .mqtt_password  # Owner read/write only
```

## Verification

Check that password is NOT visible:

```bash
# Run application
./bedroom_presence_monitor --broker test --port 1234 &

# Check process list (password should NOT appear)
ps aux | grep bedroom_presence_monitor

# Check command line (password should NOT appear)
cat /proc/$(pgrep bedroom_presence_monitor)/cmdline
```

## See Also

- [SECURITY_FIXES.md](SECURITY_FIXES.md) - Detailed security fixes
- [SECURITY_ANALYSIS.md](SECURITY_ANALYSIS.md) - Complete security analysis

