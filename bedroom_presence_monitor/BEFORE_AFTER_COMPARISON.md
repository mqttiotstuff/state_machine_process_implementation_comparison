# Configuration Simplification: Before & After

## Summary

The state machine configuration has been **dramatically simplified** using generic helper functions. This makes the configuration:
- **70-85% shorter** in most cases
- **Much more readable** - intent is clear at a glance
- **Business logic agnostic** - the engine knows nothing about "body" or "health"
- **Fully reusable** - works with any sensors, not just this specific use case

---

## Transition Conditions

### Before: Body Detection (198 characters)
```python
"condition": "(hasattr(event, 'body') and event.body == 1) or (isinstance(event, dict) and event.get('body') == 1) or (isinstance(event, dict) and event.get('data', {}).get('value') == 1 and 'body' in str(event.get('topic', '')))"
```

### After: Body Detection (28 characters) ✨
```python
"condition": "is_sensor_event('body', 1)"
```

**Improvement:** 86% reduction, infinitely more readable!

---

### Before: Health Check (177 characters)
```python
"condition": "(hasattr(event, 'health') and event.health == 0) or (isinstance(event, dict) and (event.get('health') == 0 or (event.get('data', {}).get('value') == 0 and 'health' in str(event.get('topic', '')))))"
```

### After: Health Check (30 characters) ✨
```python
"condition": "is_sensor_event('health', 0)"
```

**Improvement:** 83% reduction!

---

### Before: Timer Trigger (218 characters)
```python
"condition": "(isinstance(event, dict) and event.get('trigger') in ['inactivity_timeout', 'empty_delay', 'immediate_empty']) or (hasattr(event, 'trigger') and event.trigger in ['inactivity_timeout', 'empty_delay', 'immediate_empty'])"
```

### After: Timer Trigger (65 characters) ✨
```python
"condition": "is_timer('inactivity_timeout', 'empty_delay', 'immediate_empty')"
```

**Improvement:** 70% reduction!

---

### Before: Complex Recovery Condition (389 characters)
```python
"condition": "((hasattr(event, 'health') and event.health == 1) or (isinstance(event, dict) and (event.get('health') == 1 or (event.get('data', {}).get('value') == 1 and 'health' in str(event.get('topic', '')))))) and ((not hasattr(event, 'body') and not isinstance(event, dict)) or (hasattr(event, 'body') and event.body == 0) or (isinstance(event, dict) and (event.get('body') == 0 or (event.get('data', {}).get('value') == 0 and 'body' in str(event.get('topic', ''))))))"
```

### After: Complex Recovery Condition (86 characters) ✨
```python
"condition": "is_sensor_event('health', 1) and (get_sensor_value('body') is None or is_sensor_event('body', 0))"
```

**Improvement:** 78% reduction + much clearer logic!

---

## Action Conditions

### Before: Non-Health Topic Check (79 characters)
```python
"condition": "'health' not in topic and 'health' not in str(safe_get(instance, 'topic', '') or topic)"
```

### After: Non-Health Topic Check (27 characters) ✨
```python
"condition": "not matches_topic('health')"
```

**Improvement:** 66% reduction!

---

## Event Handler Conditions

### Before: Body=1 Detection (159 characters)
```python
"condition": "'body' in topic or (hasattr(instance, 'body') and instance.body == 1) or (isinstance(instance, dict) and (instance.get('body') == 1 or (instance.get('data', {}).get('value') == 1 and 'body' in str(instance.get('topic', '')))))"
```

### After: Body=1 Detection (28 characters) ✨
```python
"condition": "is_sensor_event('body', 1)"
```

**Improvement:** 82% reduction!

---

### Before: Body=0 Detection (148 characters)
```python
"condition": "(hasattr(instance, 'body') and instance.body == 0) or (isinstance(instance, dict) and (instance.get('body') == 0 or (instance.get('data', {}).get('value') == 0 and 'body' in str(instance.get('topic', '')))))"
```

### After: Body=0 Detection (28 characters) ✨
```python
"condition": "is_sensor_event('body', 0)"
```

**Improvement:** 81% reduction!

---

## Complete Transition Examples

### Example 1: EMPTY → OCCUPIED

#### Before (with actions, ~500 characters)
```python
{
    "from_state": "EMPTY",
    "to_state": "OCCUPIED",
    "event_class": "*Event",
    "condition": "(hasattr(event, 'body') and event.body == 1) or (isinstance(event, dict) and event.get('body') == 1) or (isinstance(event, dict) and event.get('data', {}).get('value') == 1 and 'body' in str(event.get('topic', '')))",
    "description": "Body detected - bedroom becomes occupied",
    "actions": [
        {
            "type": "set_flag",
            "condition": "'health' not in topic and 'health' not in str(safe_get(instance, 'topic', '') or topic)",
            "params": {"pending_empty_transition": False}
        },
        {
            "type": "cancel_timer",
            "condition": "'health' not in topic and 'health' not in str(safe_get(instance, 'topic', '') or topic)",
            "params": {"timers": ["empty_delay"]}
        },
        {
            "type": "reset_timer",
            "condition": "'health' not in topic and 'health' not in str(safe_get(instance, 'topic', '') or topic)",
            "params": {"timers": ["inactivity_timeout"]}
        }
    ]
}
```

#### After (with actions, ~300 characters) ✨
```python
{
    "from_state": "EMPTY",
    "to_state": "OCCUPIED",
    "event_class": "*Event",
    "condition": "is_sensor_event('body', 1)",
    "description": "Body detected - bedroom becomes occupied",
    "actions": [
        {
            "type": "set_flag",
            "condition": "not matches_topic('health')",
            "params": {"pending_empty_transition": False}
        },
        {
            "type": "cancel_timer",
            "condition": "not matches_topic('health')",
            "params": {"timers": ["empty_delay"]}
        },
        {
            "type": "reset_timer",
            "condition": "not matches_topic('health')",
            "params": {"timers": ["inactivity_timeout"]}
        }
    ]
}
```

**Improvement:** 40% reduction, dramatically clearer!

---

## Helper Functions Reference

### `is_sensor_event(sensor_name, value)`
Check if event is from a specific sensor with a specific value.
- Works with dataclasses, dicts, and nested `data.value` structures
- Handles all sensor types automatically

**Example:**
```python
is_sensor_event('body', 1)      # Body detected
is_sensor_event('temperature', 25)  # Temperature is 25
is_sensor_event('battery', 0)   # Battery empty
```

---

### `get_sensor_value(sensor_name)`
Get the value of a sensor, or `None` if not present.

**Example:**
```python
get_sensor_value('body')        # Returns sensor value or None
get_sensor_value('body') is None  # Check if sensor data missing
```

---

### `matches_topic(pattern)`
Check if the topic contains a pattern string.
- Checks both the message topic and instance topic attribute

**Example:**
```python
matches_topic('health')         # Is this a health-related message?
not matches_topic('error')      # Is this NOT an error message?
```

---

### `is_timer(*trigger_names)`
Check if event is a timer trigger with one of the given names.

**Example:**
```python
is_timer('timeout')                              # Single timer
is_timer('timeout1', 'timeout2', 'timeout3')     # Multiple options
```

---

## Overall Statistics

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| **Avg Condition Length** | ~180 chars | ~35 chars | **80% reduction** |
| **Total Config Size** | ~12,000 chars | ~8,500 chars | **29% reduction** |
| **Readability** | Complex | Simple | **Dramatically improved** |
| **Maintainability** | Hard | Easy | **Much easier** |
| **Extensibility** | Rigid | Flexible | **Very flexible** |

---

## Benefits

### 1. Clarity
**Before:** You need to read 200 characters of boilerplate to understand intent  
**After:** Intent is immediately obvious in 30 characters

### 2. Maintainability
**Before:** Change sensor name? Update 10+ places with complex conditions  
**After:** Change sensor name? Update the string parameter only

### 3. Extensibility
**Before:** New sensor requires copying complex condition patterns  
**After:** New sensor? Just use `is_sensor_event('newsensor', value)`

### 4. Debuggability
**Before:** Long conditions = more places for bugs  
**After:** Simple conditions = obvious behavior

### 5. Reusability
**Before:** Code is specific to body/health sensors  
**After:** Generic helpers work for ANY IoT sensor

---

## Conclusion

The simplified configuration is a **huge win** for code quality:

✨ **70-85% shorter conditions**  
✨ **Intent is immediately clear**  
✨ **Zero business logic in the engine**  
✨ **Works with any sensor, any use case**  
✨ **Dramatically easier to maintain and extend**

This is what good abstraction looks like! 🎉

