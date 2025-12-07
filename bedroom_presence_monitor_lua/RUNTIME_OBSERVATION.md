# Runtime Observation: Events and States

**Date:** 2025-12-07  
**Program:** bedroom_presence_monitor_lua  
**Status:** Running, waiting for MQTT connection

## Initialization Observations

### ✅ State Machine Initialization

```
✓ State machine built: bedroom_presence_monitor
  Initial state: EMPTY
  States: 3
  Transitions: 6
  Timers: 2
  Event handlers: 2
```

**States Configured:**
1. **EMPTY** (initial state) - "Bedroom is empty - no body detected"
2. **OCCUPIED** - "Bedroom is occupied - body detected"
3. **UNKNOWN** - "Device health issue or no recent data"

**Transitions Configured:**
1. EMPTY → OCCUPIED (on body=1)
2. OCCUPIED → EMPTY (on timer: inactivity_timeout or empty_delay)
3. EMPTY → UNKNOWN (on health=0)
4. OCCUPIED → UNKNOWN (on health=0)
5. UNKNOWN → EMPTY (on health=1 and body=0 or no body)
6. UNKNOWN → OCCUPIED (on health=1 and body=1)

**Timers Configured:**
1. `inactivity_timeout` (30s) - OCCUPIED state
2. `empty_delay` (30s) - OCCUPIED state

**Event Handlers Configured:**
1. Body=1 handler - Resets timers, updates context
2. Body=0 handler - Manages empty transition delay

### ✅ State Machine Engine

```
✓ State machine engine created for home/esp04
  Current state: EMPTY
```

**Current Status:**
- State: **EMPTY** (initial state)
- No active timers (EMPTY state has no timers)
- Waiting for MQTT events

### ✅ MQTT Configuration

```
MQTT config: broker=192.168.4.16:1883, username=sys
```

**Configuration:**
- Broker: 192.168.4.16:1883
- Username: sys
- Password: sys (configured)
- Client ID: statemachine_bedroom_presence_monitor
- Topics to subscribe:
  - `home/esp04/sensors/health`
  - `home/esp04/sensors/body`

## Expected Event Flow

### Scenario 1: Body Detection (EMPTY → OCCUPIED)

**Event:**
```
Topic: home/esp04/sensors/body
Payload: {"value": 1} or 1
```

**Expected Behavior:**
1. Ingest payload → Create `SensorsBodyEvent` instance
2. Event handler (body=1) executes:
   - Set `pending_empty_transition = false`
   - Cancel `empty_delay` timer
   - Update `last_body_detection_time = now()`
   - Reset `inactivity_timeout` timer
3. Transition: **EMPTY → OCCUPIED**
4. Timers started: `inactivity_timeout` (30s)
5. State change published to `analysis/bedroom_presence_monitor`

**Output Expected:**
```
📥 Received message on home/esp04/sensors/body: {"value":1}
  Processed: type=event, processed=true
  State: EMPTY -> OCCUPIED
📤 Published state change to analysis/bedroom_presence_monitor: EMPTY -> OCCUPIED
⏱ Started timer: inactivity_timeout (expires in 30s)
```

### Scenario 2: No Movement Detected (OCCUPIED → EMPTY via delay)

**Event:**
```
Topic: home/esp04/sensors/body
Payload: {"value": 0} or 0
```

**Expected Behavior (if in OCCUPIED state):**
1. Event handler (body=0) executes:
   - Set `pending_empty_transition = true`
   - Cancel `inactivity_timeout` timer
   - Reset `empty_delay` timer (30s)
2. After 30 seconds: `empty_delay` timer fires
3. Transition: **OCCUPIED → EMPTY**
4. State change published

**Output Expected:**
```
📥 Received message on home/esp04/sensors/body: {"value":0}
  Processed: type=event, processed=true
  State: OCCUPIED -> OCCUPIED (no immediate transition)
⏱ Started timer: empty_delay (expires in 30s)
... (30 seconds later) ...
⏰ Timer 'empty_delay' fired!
  State: OCCUPIED -> EMPTY
📤 Published state change to analysis/bedroom_presence_monitor: OCCUPIED -> EMPTY
```

### Scenario 3: Inactivity Timeout (OCCUPIED → EMPTY)

**Trigger:**
- No body=1 events for 30 seconds while in OCCUPIED state
- `inactivity_timeout` timer expires

**Expected Behavior:**
1. Timer fires after 30 seconds
2. Timer event created with `trigger: "inactivity_timeout"`
3. Transition: **OCCUPIED → EMPTY**
4. State change published

**Output Expected:**
```
⏰ Timer 'inactivity_timeout' fired!
  State: OCCUPIED -> EMPTY
📤 Published state change to analysis/bedroom_presence_monitor: OCCUPIED -> EMPTY
```

### Scenario 4: Health Issue (→ UNKNOWN)

**Event:**
```
Topic: home/esp04/sensors/health
Payload: {"value": 0} or 0
```

**Expected Behavior:**
- From EMPTY: **EMPTY → UNKNOWN**
- From OCCUPIED: **OCCUPIED → UNKNOWN**
- Timers cancelled

**Output Expected:**
```
📥 Received message on home/esp04/sensors/health: {"value":0}
  Processed: type=state, processed=true
  State: EMPTY -> UNKNOWN (or OCCUPIED -> UNKNOWN)
📤 Published state change to analysis/bedroom_presence_monitor
```

## Current Runtime Status

**Program State:**
- ✅ State machine initialized
- ✅ Initial state: **EMPTY**
- ⏳ Waiting for MQTT connection
- ⏳ Waiting for incoming events

**Connection Status:**
- ⚠️ MQTT connection error: "failed to open network connection"
- This may be due to:
  - Broker not reachable
  - Network connectivity issue
  - URI format issue

**Next Steps to Observe Events:**
1. Fix MQTT connection (check broker accessibility)
2. Once connected, monitor for messages on subscribed topics
3. Observe state transitions as events are processed
4. Monitor timer behavior when in OCCUPIED state

## State Transition Diagram

```
         [EMPTY] (initial)
            |
    body=1  |  health=0
            |     |
            v     v
        [OCCUPIED] → [UNKNOWN]
            |           |
    timer/timeout | health=1 + body
    body=0 (delay)|     |
            |     |     |
            v     |     v
         [EMPTY] ←─────┘
```

## Timer Behavior

**In OCCUPIED State:**
- `inactivity_timeout`: Starts when entering OCCUPIED, resets on body=1
- `empty_delay`: Starts when body=0 received, cancelled on body=1

**Timer Check Frequency:** Every 100ms (via ioloop)

## Event Processing Flow

1. **MQTT Message Received** → `on_message` callback
2. **Payload Ingestion** → `ingester:ingest()` creates event/state instance
3. **Event Handler Execution** → Actions executed (timers, flags, context)
4. **State Machine Processing** → `process_event()` checks transitions
5. **State Transition** (if matched) → Update state, start/stop timers
6. **State Change Published** → MQTT publish to `analysis/bedroom_presence_monitor`

