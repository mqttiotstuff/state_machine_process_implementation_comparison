# Security Analysis: bedroom_presence_monitor_lua

**Analysis Date**: 2025-12-07  
**Target**: `main.lua` and `compiled/main.luac`  
**Analysis Type**: Static code analysis and bytecode inspection

## Executive Summary

This document provides a security analysis of the `bedroom_presence_monitor_lua` application, focusing on potential vulnerabilities, security best practices, and recommendations.

## Analysis Methodology

1. **Source Code Analysis**: Review of `main.lua` for security issues
2. **Bytecode Analysis**: Inspection of `compiled/main.luac` for embedded secrets
3. **String Extraction**: Analysis of hardcoded values in bytecode
4. **Dependency Review**: Analysis of external library usage

## Findings

### 🔴 HIGH SEVERITY

#### 1. Hardcoded Credentials ✅ FIXED

**Location**: `main.lua` (command line argument parsing)

**Issue**: Password values were passed via command line arguments, which can be visible in:
- Process lists (`ps aux`)
- `/proc/<pid>/cmdline`
- Shell history
- Docker/Kubernetes logs

**Status**: ✅ **FIXED** - Password now loaded from:
1. `MQTT_PASSWORD` environment variable (preferred)
2. `--password-file` command line option
3. `.mqtt_password` file (default location)
4. `MQTT_PASSWORD_FILE` environment variable (custom file path)
5. Command line `--password` (deprecated, shows warning)

**Implementation**:
```lua
-- SECURITY: Load password from environment variable first (most secure)
args.password = os.getenv("MQTT_PASSWORD")

-- If not in environment, try password file
if not args.password then
    local password_file = os.getenv("MQTT_PASSWORD_FILE") or ".mqtt_password"
    local file = io.open(password_file, "r")
    if file then
        args.password = file:read("*line"):match("^%s*(.-)%s*$")
        file:close()
    end
end

-- Command line --password is deprecated (shows warning)
-- Final fallback with warning
```

**Security Improvements**:
- ✅ Password no longer visible in process lists
- ✅ Password not logged (replaced with `***` in output)
- ✅ Environment variable support (Docker/Kubernetes friendly)
- ✅ File-based password support
- ✅ Backward compatible (with deprecation warning)

### 🟡 MEDIUM SEVERITY

#### 2. Command Line Argument Parsing

**Location**: `main.lua` (argument parsing section)

**Issue**: Command line arguments are parsed without validation

**Risk**:
- Injection attacks via malformed arguments
- Buffer overflow (less likely in Lua, but still possible)
- Argument confusion attacks

**Current Code**:
```lua
for i = 1, #arg do
    if arg[i] == "--broker" then
        args.broker = arg[i + 1] or "192.168.4.16"
    -- ...
end
```

**Recommendation**:
- ✅ Validate all input arguments
- ✅ Sanitize broker addresses (prevent injection)
- ✅ Validate port numbers (range check)
- ✅ Use argument parsing library with validation

**Fix**:
```lua
-- Validate broker address
if args.broker then
    -- Check for injection attempts
    if string.match(args.broker, "[^%w%.%-:]") then
        error("Invalid broker address")
    end
end

-- Validate port
if args.port then
    local port = tonumber(args.port)
    if not port or port < 1 or port > 65535 then
        error("Invalid port number")
    end
    args.port = port
end
```

#### 3. Network Security

**Location**: MQTT connection code

**Issue**: 
- No TLS/SSL verification mentioned
- MQTT credentials sent in plain text (if not using TLS)
- No certificate validation

**Risk**:
- Man-in-the-middle attacks
- Credential interception
- Unencrypted data transmission

**Recommendation**:
- ✅ Use MQTT over TLS (mqtts://)
- ✅ Verify server certificates
- ✅ Use certificate pinning for critical deployments
- ✅ Document TLS requirements

#### 4. Error Handling

**Location**: Throughout `main.lua`

**Issue**: Some error handlers may expose sensitive information

**Current Code**:
```lua
mqtt_client:on_error(function(err)
    io.stderr:write("MQTT Error: " .. tostring(err) .. "\n")
end)
```

**Risk**:
- Error messages may leak sensitive information
- Stack traces may expose internal structure

**Recommendation**:
- ✅ Sanitize error messages in production
- ✅ Log errors securely (don't expose to stdout/stderr)
- ✅ Use structured logging

### 🟢 LOW SEVERITY / BEST PRACTICES

#### 5. Input Validation

**Issue**: MQTT topic and payload handling

**Recommendation**:
- ✅ Validate MQTT topic names
- ✅ Validate payload size limits
- ✅ Sanitize payload content

#### 6. Resource Limits

**Issue**: No explicit resource limits

**Recommendation**:
- ✅ Set memory limits
- ✅ Set CPU limits
- ✅ Set connection timeouts
- ✅ Set message size limits

## Bytecode Analysis

### String Extraction from main.luac

**Analysis Method**: Extracted strings from compiled bytecode

**Findings**:
- ✅ No hardcoded passwords in bytecode (good)
- ✅ No API keys found in bytecode
- ✅ Function names and module paths visible (expected)
- ⚠️  Debug strings present (should be removed in production)

**Recommendation**:
- Remove debug logging in production builds
- Strip debug symbols if possible
- Use conditional compilation for debug code

## Security Best Practices Checklist

### ✅ Implemented

- [x] Error handling with xpcall
- [x] Module isolation (separate modules)
- [x] No eval() or load() with user input
- [x] No os.execute() or io.popen()

### ⚠️ Needs Improvement

- [ ] Credential management (use environment variables)
- [ ] Input validation (command line arguments)
- [ ] Network security (TLS/SSL)
- [ ] Error message sanitization
- [ ] Resource limits
- [ ] Logging security

## Recommendations

### Immediate Actions (High Priority)

1. **Remove Hardcoded Credentials**
   ```lua
   -- Replace with:
   args.password = os.getenv("MQTT_PASSWORD")
   if not args.password then
       error("MQTT_PASSWORD environment variable required")
   end
   ```

2. **Add Input Validation**
   ```lua
   -- Validate all inputs before use
   local function validate_broker(addr)
       -- Implementation
   end
   ```

3. **Implement TLS for MQTT**
   ```lua
   -- Use mqtts:// or configure TLS
   mqtt_client:set_tls(...)
   ```

### Short-term Improvements (Medium Priority)

1. **Secure Logging**
   - Remove debug output in production
   - Use structured logging
   - Sanitize error messages

2. **Resource Limits**
   - Set memory limits
   - Set connection timeouts
   - Set message size limits

3. **Configuration Management**
   - Use configuration files with proper permissions
   - Support environment variables
   - Document security requirements

### Long-term Improvements (Low Priority)

1. **Security Testing**
   - Implement fuzzing tests
   - Penetration testing
   - Dependency scanning

2. **Monitoring**
   - Security event logging
   - Anomaly detection
   - Alerting on suspicious activity

## Docker Security Considerations

### Current Setup

The distroless Docker image provides:
- ✅ No shell (reduces attack surface)
- ✅ Non-root user (minimal privileges)
- ✅ Minimal base image (fewer vulnerabilities)

### Additional Recommendations

1. **Secrets Management**
   ```yaml
   # Kubernetes example
   env:
   - name: MQTT_PASSWORD
     valueFrom:
       secretKeyRef:
         name: mqtt-credentials
         key: password
   ```

2. **Network Policies**
   - Restrict network access
   - Use service mesh for encryption
   - Implement network segmentation

3. **Image Scanning**
   ```bash
   docker scan bedroom_presence_monitor:latest
   ```

## Compliance Considerations

### Data Protection

- ✅ No personal data stored
- ✅ No database connections
- ⚠️  MQTT messages may contain sensitive data (ensure TLS)

### Access Control

- ✅ Minimal privileges (non-root)
- ⚠️  Credential management needs improvement

### Audit Logging

- ⚠️  No structured audit logs
- ⚠️  Debug output may contain sensitive info

## Conclusion

### Overall Security Posture

**Rating**: 🟡 **MODERATE**

**Strengths**:
- ✅ No code injection vulnerabilities
- ✅ No unsafe function calls
- ✅ Good error handling structure
- ✅ Minimal attack surface (distroless)

**Weaknesses**:
- 🔴 Hardcoded/default credentials
- 🟡 Missing input validation
- 🟡 No TLS/SSL enforcement
- 🟡 Error messages may leak info

### Priority Actions

1. **CRITICAL**: Remove hardcoded credentials, use environment variables
2. **HIGH**: Add input validation for all user inputs
3. **HIGH**: Implement TLS for MQTT connections
4. **MEDIUM**: Sanitize error messages
5. **MEDIUM**: Add resource limits

## Tools Used

- `strings` - String extraction from bytecode
- `luac -l` - Lua bytecode disassembler
- Static code analysis (manual review)
- Pattern matching for security issues

## References

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Lua Security Best Practices](https://www.lua.org/manual/5.3/manual.html#4)
- [MQTT Security](https://www.hivemq.com/blog/mqtt-security-fundamentals/)
- [Distroless Security](https://github.com/GoogleContainerTools/distroless)

