# Health Sensor: Why Test for 0?

## What the Health Sensor Reports

The `home/esp04/sensors/health` topic publishes the **internal free memory** of the ESP04 device in **bytes**.

- Example values: `10320` (10,320 bytes = ~10 KB free)
- Published approximately every 1 second
- Type: State (not event)

## Why Test for `health == 0`?

### Current Logic

```python
condition="is_sensor_event('health', 0)"
```

This checks if the device has **0 bytes of free memory**, which means:
- ✅ **Device is completely out of memory**
- ✅ **Device is in critical state** - may crash or malfunction
- ✅ **Sensor readings cannot be trusted** - device may be unstable

### Normalization

The state machine engine normalizes health values:
```python
health_normalized = 0 if health_value == 0 else 1
```

- `0 bytes free` → normalized to `0` (unhealthy)
- `> 0 bytes free` → normalized to `1` (healthy)

So `is_sensor_event('health', 0)` checks for the normalized value `0`, which means the device has run out of memory.

## State Machine Behavior

### When `health == 0` (Out of Memory)
- **EMPTY → UNKNOWN**: Device ran out of memory, can't trust readings
- **OCCUPIED → UNKNOWN**: Device ran out of memory, can't trust readings

### When `health == 1` (Has Memory)
- **UNKNOWN → EMPTY**: Device recovered, bedroom is empty
- **UNKNOWN → OCCUPIED**: Device recovered, bedroom is occupied

## Is This the Right Approach?

### ✅ Current Approach (Simple)
**Pros:**
- Simple and clear: 0 = unhealthy, >0 = healthy
- Catches critical failures (device out of memory)
- Easy to understand and maintain

**Cons:**
- Only detects when memory is completely exhausted
- Doesn't warn about low memory before it's too late
- Device might be unstable before reaching 0 bytes

### ⚠️ Alternative: Low Memory Threshold

You could add a threshold to detect low memory earlier:

```python
MIN_HEALTHY_MEMORY_BYTES = 1000  # 1KB minimum

# Check for low memory
if health_value == 0:
    # Out of memory - critical
    return "unhealthy"
elif health_value < MIN_HEALTHY_MEMORY_BYTES:
    # Low memory - warning
    return "low_memory"
else:
    # Healthy
    return "healthy"
```

**Pros:**
- Catches memory issues before device runs out
- More proactive monitoring
- Could prevent device crashes

**Cons:**
- More complex logic
- Need to define appropriate threshold
- Might trigger false alarms

## Recommendation

### Option 1: Keep Current Logic (Recommended for Now)
- ✅ Simple and works correctly
- ✅ Catches critical failures
- ✅ Easy to maintain

**Use this if:** You want simplicity and only care about critical failures.

### Option 2: Add Low Memory Threshold
- ✅ More proactive
- ✅ Better monitoring
- ⚠️ More complex

**Use this if:** You want to catch memory issues before they become critical.

### Option 3: Enhanced Monitoring (Future)
- Log memory values for analysis
- Track memory trends
- Alert on low memory without changing state

**Use this if:** You want comprehensive monitoring without changing state machine behavior.

## Current Implementation Summary

| Health Value | Normalized | Meaning | State Transition |
|--------------|------------|---------|------------------|
| `0 bytes` | `0` | Out of memory (critical) | → UNKNOWN |
| `> 0 bytes` | `1` | Has memory (healthy) | Normal operation |
| `> 0 bytes` (from UNKNOWN) | `1` | Recovered | → EMPTY/OCCUPIED |

## Conclusion

Testing for `health == 0` is **correct** - it detects when the device has completely run out of memory, which is a critical failure that makes sensor readings unreliable. The device should transition to UNKNOWN state in this case.

The question is whether you also want to detect **low memory** (e.g., < 1000 bytes) before it reaches 0. This would be more proactive but adds complexity.

**Current implementation is functionally correct** - it properly handles the critical case of device running out of memory.

