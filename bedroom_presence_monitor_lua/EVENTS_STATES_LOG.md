# Events and States Observation Log

## Program Execution Summary

### Initialization

**State Machine Configuration:**
- ✅ State machine built: `bedroom_presence_monitor`
- ✅ Initial state: **EMPTY**
- ✅ States: 3 (EMPTY, OCCUPIED, UNKNOWN)
- ✅ Transitions: 6
- ✅ Timers: 2 (inactivity_timeout, empty_delay)
- ✅ Event handlers: 2 (body=1, body=0)

**State Machine Engine:**
- ✅ Engine created for `home/esp04`
- ✅ Current state: **EMPTY**

**MQTT Configuration:**
- ✅ Broker: 192.168.4.16:1883
- ✅ Username: sys
- ✅ Password: xxxxxxx
- ✅ Client ID: statemachine_bedroom_presence_monitor

### Observed Behavior

**Program Start:**
1. State machine builds successfully
2. Initial state is **EMPTY** (as expected)
3. MQTT client configured with credentials
4. Program attempts to connect to MQTT broker
5. IOLoop starts running

**Current Status:**
- Program is running and waiting for MQTT connection
- State machine is initialized in **EMPTY** state
- Timers are not active (EMPTY state has no timers)
- Waiting for MQTT messages to trigger state transitions

### Expected Events and State Transitions

**When MQTT messages are received:**

1. **Body Sensor Event (body=1):**
   - Event: `home/esp04/sensors/body` with payload `{"value": 1}` or `1`
   - Expected transition: **EMPTY → OCCUPIED**
   - Actions:
     - Set `pending_empty_transition = false`
     - Cancel `empty_delay` timer
     - Update `last_body_detection_time`
     - Reset `inactivity_timeout` timer
   - Timers started: `inactivity_timeout` (30 seconds)

2. **Body Sensor Event (body=0):**
   - Event: `home/esp04/sensors/body` with payload `{"value": 0}` or `0`
   - Expected behavior (if in OCCUPIED state):
     - Set `pending_empty_transition = true`
     - Cancel `inactivity_timeout` timer
     - Reset `empty_delay` timer (30 seconds)
   - After 30 seconds: **OCCUPIED → EMPTY** (via `empty_delay` timer)

3. **Health Sensor Event (health=0):**
   - Event: `home/esp04/sensors/health` with payload `{"value": 0}` or `0`
   - Expected transition: **EMPTY → UNKNOWN** or **OCCUPIED → UNKNOWN**

4. **Health Sensor Event (health=1):**
   - Event: `home/esp04/sensors/health` with payload `{"value": 1}` or `1`
   - Expected transitions:
     - **UNKNOWN → EMPTY** (if body=0 or no body)
     - **UNKNOWN → OCCUPIED** (if body=1)

5. **Timer Events:**
   - `inactivity_timeout`: Fires after 30 seconds of no movement in OCCUPIED state
     - Expected transition: **OCCUPIED → EMPTY**
   - `empty_delay`: Fires after 30 seconds when `pending_empty_transition = true`
     - Expected transition: **OCCUPIED → EMPTY**

### State Machine States

1. **EMPTY**
   - Description: Bedroom is empty - no body detected
   - Initial state: Yes
   - Timers: None

2. **OCCUPIED**
   - Description: Bedroom is occupied - body detected
   - Initial state: No
   - Timers: `inactivity_timeout`, `empty_delay`

3. **UNKNOWN**
   - Description: Device health issue or no recent data
   - Initial state: No
   - Timers: None

### Monitoring

To observe events and states in real-time, the program will output:

- `📥 Received message on <topic>: <payload>` - When MQTT message received
- `Processed: type=<type>, processed=<bool>` - Message processing result
- `State: <old> -> <new>` - State transitions
- `📤 Published state change to <topic>` - State change published
- `⏰ Timer '<name>' fired!` - Timer expiration
- `⏱ Started timer: <name>` - Timer started
- `🔄 Resetting timer: <name>` - Timer reset

### Next Steps

1. **Verify MQTT Connection:** Check if connection is established (should see "✓ Connected" message)
2. **Monitor Incoming Messages:** Watch for messages on `home/esp04/sensors/body` and `home/esp04/sensors/health`
3. **Observe State Transitions:** Track state changes from EMPTY → OCCUPIED → EMPTY
4. **Verify Timers:** Check that timers start when entering OCCUPIED and fire correctly

