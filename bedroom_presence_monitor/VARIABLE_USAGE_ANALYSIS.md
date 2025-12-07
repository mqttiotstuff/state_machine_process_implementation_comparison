# Variable Usage Analysis

## Summary

All three variables at lines 36-38 are **actively used** in the codebase.

## 1. `min_healthy_memory_bytes` ✅ USED

**Purpose**: Configurable threshold for low memory detection (default: 2000 bytes = 2KB)

**Usage Locations**:

1. **Line 122** - `_is_health_unhealthy()` method:
   ```python
   if health_value < self.min_healthy_memory_bytes:
       return True  # Low memory - below threshold
   ```
   - Used to determine if device memory is unhealthy

2. **Line 392** - Logging when memory is low:
   ```python
   print(f"⚠️  Device memory low: {health_value} bytes free (threshold: {self.min_healthy_memory_bytes} bytes)", flush=True)
   ```
   - Used in error/warning messages

**Status**: ✅ **ACTIVELY USED** - Critical for low memory detection

---

## 2. `last_body_detection_time` ✅ USED

**Purpose**: Tracks when body sensor last detected movement (for inactivity timeout)

**Usage Locations**:

1. **Line 62** - `_get_timer_context()`:
   ```python
   'last_body_detection_time': self.last_body_detection_time,
   ```
   - Passed to timer manager for timer condition evaluation

2. **Line 152** - `_get_action_context()`:
   ```python
   'last_body_detection_time': self.last_body_detection_time,
   ```
   - Available in action condition expressions

3. **Line 204** - Action context:
   - Available in action value expressions

4. **Lines 278-284** - `_execute_actions()` - Update context action:
   ```python
   if key == "last_body_detection_time":
       if value is None:
           self.last_body_detection_time = None
       elif isinstance(value, datetime):
           self.last_body_detection_time = value
       else:
           self.last_body_detection_time = datetime.now()
   ```
   - Updated when actions modify context

5. **Lines 433-434** - When transitioning to OCCUPIED:
   ```python
   if self.last_body_detection_time is None:
       self.last_body_detection_time = datetime.now()
   ```
   - Set when body is first detected

6. **Line 538** - `reset()` method:
   ```python
   self.last_body_detection_time = None
   ```
   - Reset when state machine resets

7. **Lines 548, 556-557** - `get_inactivity_info()`:
   ```python
   "last_detection": self.last_body_detection_time.isoformat() if self.last_body_detection_time else None,
   # ...
   if self.last_body_detection_time:
       elapsed = (datetime.now() - self.last_body_detection_time).total_seconds()
   ```
   - Used for reporting inactivity timeout information

**Status**: ✅ **ACTIVELY USED** - Critical for inactivity timeout logic

---

## 3. `pending_empty_transition` ✅ USED

**Purpose**: Flag indicating that an empty transition is pending (waiting for delay timer)

**Usage Locations**:

1. **Line 63** - `_get_timer_context()`:
   ```python
   'pending_empty_transition': self.pending_empty_transition,
   ```
   - Passed to timer manager for timer condition evaluation

2. **Line 153** - `_get_action_context()`:
   ```python
   'pending_empty_transition': self.pending_empty_transition,
   ```
   - Available in action condition expressions

3. **Line 205** - Action context:
   - Available in action value expressions

4. **Lines 285-286** - `_execute_actions()` - Update context action:
   ```python
   elif key == "pending_empty_transition":
       self.pending_empty_transition = bool(value)
   ```
   - Updated when actions modify context

5. **Lines 305-306** - `_execute_actions()` - Set flag action:
   ```python
   if flag_name == "pending_empty_transition":
       self.pending_empty_transition = bool(flag_value)
   ```
   - Updated when actions set flags

6. **Line 537** - `reset()` method:
   ```python
   self.pending_empty_transition = False
   ```
   - Reset when state machine resets

**Status**: ✅ **ACTIVELY USED** - Critical for empty delay timer logic

---

## Usage in State Machine Configuration

All three variables are also referenced in the state machine configuration:

### `min_healthy_memory_bytes`
- Used implicitly through `_is_health_unhealthy()` which normalizes health values
- Health conditions check for `health == 0` (normalized), which includes low memory

### `last_body_detection_time`
- Referenced in timer check conditions:
  ```python
  "check_condition": "timer_data.get('last_body_detection_time') is None or ..."
  ```
- Updated via actions:
  ```python
  Action.update_context(last_body_detection_time="datetime.now()")
  ```

### `pending_empty_transition`
- Referenced in timer check conditions:
  ```python
  "check_condition": "timer_data.get('pending_empty_transition', False) == True"
  ```
- Referenced in action conditions:
  ```python
  .when("state == 'OCCUPIED' and pending_empty_transition")
  ```
- Updated via actions:
  ```python
  Action.set_flag(pending_empty_transition=True)
  ```

---

## Conclusion

✅ **All three variables are actively used and necessary:**

1. **`min_healthy_memory_bytes`** - Used for low memory detection (prevents device crashes)
2. **`last_body_detection_time`** - Used for inactivity timeout calculations
3. **`pending_empty_transition`** - Used for empty delay timer logic

**Recommendation**: Keep all three variables - they are essential for the state machine's functionality.

