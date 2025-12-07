# Timer System Fixes - OCCUPIED to EMPTY Transition

## Issues Found and Fixed

### 1. ✅ Timer Event Missing `trigger` Field
**Problem:** Timer events didn't include the `trigger` field, so `is_timer('inactivity_timeout', 'empty_delay', 'immediate_empty')` condition couldn't match timer events.

**Fix:** 
- Updated `trigger_timer()` in `timer_manager/mod.rs` to always set `trigger` field to the timer name
- Ensures timer events can be matched by the transition condition

**Location:** `src/lib_state_machine/timer_manager/mod.rs` (lines 163-175)

### 2. ✅ Timer `event_data` Not Configured
**Problem:** Timers were created without `event_data`, so when they fired, the events didn't have the necessary fields (`body`, `data`, `trigger`) for condition evaluation.

**Fix:**
- Added `with_event_data()` method to `Timer` struct
- Updated timer creation in `main.rs` to include proper `event_data`:
  ```rust
  .with_event_data(json!({
      "body": 0,
      "data": {"value": 0},
      "trigger": "timer_name"
  }))
  ```

**Location:** 
- `src/lib_state_machine/state_machine/timer.rs` (added builder methods)
- `src/main.rs` (lines 316-344)

### 3. ✅ Missing Event Handlers
**Problem:** Critical event handlers for managing timer state were completely missing:
- No handler for `body=1` (movement detected) to reset inactivity timeout
- No handler for `body=0` (no movement) to start empty_delay timer

**Fix:**
- Added event handler for `body=1` that:
  - Clears `pending_empty_transition` flag
  - Cancels `empty_delay` timer
  - Updates `last_body_detection_time` context variable
  - Resets `inactivity_timeout` timer (when in OCCUPIED state)
  
- Added event handler for `body=0` that:
  - If already pending empty transition, triggers it immediately
  - Otherwise, sets `pending_empty_transition` flag
  - Cancels `inactivity_timeout` timer
  - Resets `empty_delay` timer
  - Cleans up timers when not in OCCUPIED state

**Location:** `src/main.rs` (lines 346-429)

### 4. ✅ Timer `check_condition` Not Implemented
**Problem:** TODO comment indicated `check_condition` evaluation was not implemented, so timers with conditions wouldn't work correctly.

**Fix:**
- Implemented `check_condition` evaluation in `start_timers_for_state()`
- Timers with `check_condition` are only started if the condition evaluates to `true`
- Uses the same condition evaluation system as transitions

**Location:** `src/lib_state_machine/timer_manager/mod.rs` (lines 128-155)

## How It Works Now

### Timer Flow for OCCUPIED → EMPTY Transition

1. **Entering OCCUPIED State:**
   - `inactivity_timeout` timer starts (30 seconds)
   - If body sensor detects movement (`body=1`), timer resets

2. **Body Sensor = 0 (No Movement):**
   - Event handler sets `pending_empty_transition = true`
   - Cancels `inactivity_timeout` timer
   - Starts `empty_delay` timer (30 seconds)

3. **Timer Expires:**
   - Timer creates event with `trigger: "empty_delay"` or `trigger: "inactivity_timeout"`
   - Event includes `body: 0` and `data: {value: 0}`
   - Transition condition `is_timer('inactivity_timeout', 'empty_delay', 'immediate_empty')` matches
   - State transitions from OCCUPIED → EMPTY

4. **Body Sensor = 1 (Movement Detected):**
   - Event handler clears `pending_empty_transition` flag
   - Cancels `empty_delay` timer
   - Resets `inactivity_timeout` timer
   - Updates `last_body_detection_time`

## Testing

To verify the fixes work:

1. **Test inactivity timeout:**
   - Enter OCCUPIED state
   - Wait 30 seconds without body sensor events
   - Should transition to EMPTY

2. **Test empty delay:**
   - Enter OCCUPIED state
   - Receive `body=0` event
   - Wait 30 seconds
   - Should transition to EMPTY

3. **Test timer reset:**
   - Enter OCCUPIED state
   - Receive `body=1` event before timer expires
   - Timer should reset, no transition should occur

## Files Modified

1. `src/lib_state_machine/timer_manager/mod.rs`
   - Fixed `trigger_timer()` to set `trigger` field
   - Implemented `check_condition` evaluation

2. `src/lib_state_machine/state_machine/timer.rs`
   - Added `with_event_data()`, `with_check_condition()`, `with_description()` builder methods

3. `src/lib_state_machine/state_machine/event_handler.rs`
   - Added `with_actions()` and `with_description()` builder methods

4. `src/main.rs`
   - Updated timer creation with `event_data`
   - Added event handlers for `body=1` and `body=0`

## Remaining Considerations

- Timer `check_condition` evaluation currently doesn't have access to `timer_data` (for things like `last_body_detection_time`). This may need to be added if complex timer conditions are needed.
- The Python version uses `datetime.now()` for `last_body_detection_time`, but the Rust version uses RFC3339 strings. This should work fine for comparisons.

## Status

✅ All critical timer functionality is now implemented and should work correctly for OCCUPIED → EMPTY transitions.

