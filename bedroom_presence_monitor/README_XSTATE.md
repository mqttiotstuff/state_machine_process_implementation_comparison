# XState Machine Definition for Bedroom Presence Monitor

This directory contains XState machine definitions for the bedroom presence monitor state machine.

## Files

- `bedroom_presence_monitor.xstate.js` - Complete XState machine with TypeScript/JavaScript implementation
- `bedroom_presence_monitor.xstate.json` - JSON schema representation (for visualization tools)
- `xstate-guards.js` - Guard functions used by the XState machine

## States

### EMPTY
- **Description**: Bedroom is empty - no body detected
- **Initial State**: Yes
- **Transitions**:
  - `BODY_DETECTED` → OCCUPIED (when body sensor value = 1)
  - `HEALTH_UNHEALTHY` → UNKNOWN (when health sensor value = 0)

### OCCUPIED
- **Description**: Bedroom is occupied - body detected
- **Substates**:
  - **monitoring**: Actively monitoring for movement
    - Inactivity timeout: 30 seconds - automatically transitions to EMPTY if no movement
    - Events:
      - `BODY_NOT_DETECTED` → delaying (when body sensor value = 0)
      - `BODY_DETECTED` → monitoring (resets timer when body sensor value = 1)
      - `HEALTH_UNHEALTHY` → UNKNOWN (when health sensor value = 0)
  
  - **delaying**: Waiting 30 seconds before transitioning to EMPTY
    - Empty delay: 30 seconds
    - Events:
      - `BODY_DETECTED` → monitoring (cancels delay, stays OCCUPIED)
      - `BODY_NOT_DETECTED` → EMPTY (immediate transition if sensor confirms 0 again)
      - `HEALTH_UNHEALTHY` → UNKNOWN (when health sensor value = 0)

### UNKNOWN
- **Description**: Device health issue or no recent data
- **Transitions**:
  - `HEALTH_RECOVERED_EMPTY` → EMPTY (when health = 1 and body = 0 or not present)
  - `HEALTH_RECOVERED_OCCUPIED` → OCCUPIED (when health = 1 and body = 1)

## Events

### Body Sensor Events
- `BODY_DETECTED`: Body sensor value = 1 (movement detected)
- `BODY_NOT_DETECTED`: Body sensor value = 0 (no movement)

### Health Sensor Events
- `HEALTH_UNHEALTHY`: Health sensor value = 0 (device unhealthy)
- `HEALTH_RECOVERED_EMPTY`: Health sensor value = 1 and body = 0 (device recovered, bedroom empty)
- `HEALTH_RECOVERED_OCCUPIED`: Health sensor value = 1 and body = 1 (device recovered, bedroom occupied)

## Timing Configuration

- **Empty Delay**: 30 seconds
  - Delay before transitioning to EMPTY when sensor reports no movement
  - Prevents false EMPTY transitions when person is present but still
  - Timer resets if movement is detected during delay

- **Inactivity Timeout**: 30 seconds
  - Checks if no movement detected during the last 30 seconds
  - Automatically transitions to EMPTY if no movement detected

## Usage Example

```javascript
import { interpret } from 'xstate';
import { bedroomPresenceMonitorMachine, createBodyEvent, createHealthEvent } from './bedroom_presence_monitor.xstate.js';

// Create and start the state machine service
const service = interpret(bedroomPresenceMonitorMachine)
  .onTransition((state) => {
    console.log('Current state:', state.value);
    console.log('Context:', state.context);
    
    // Publish state changes to MQTT
    if (state.changed) {
      publishStateChange(state.value, state.context);
    }
  })
  .onDone(() => {
    console.log('State machine stopped');
  })
  .start();

// Body sensor detects movement
service.send(createBodyEvent(1));
// Output: Current state: { OCCUPIED: 'monitoring' }

// Body sensor detects no movement (starts 30-second delay)
service.send(createBodyEvent(0));
// Output: Current state: { OCCUPIED: 'delaying' }

// Body sensor detects movement again (cancels delay)
service.send(createBodyEvent(1));
// Output: Current state: { OCCUPIED: 'monitoring' }

// Health sensor reports unhealthy
service.send(createHealthEvent(0));
// Output: Current state: UNKNOWN

// Health sensor reports healthy with body detected
service.send({
  type: 'HEALTH_RECOVERED_OCCUPIED',
  health: 1,
  body: 1,
});
// Output: Current state: { OCCUPIED: 'monitoring' }
```

## Event Creators

Helper functions to create properly formatted events:

```javascript
// Create body sensor event
const bodyEvent = createBodyEvent(1); // or 0
// Returns: { type: 'BODY_DETECTED', body: 1, data: { value: 1 }, timestamp: '...' }

// Create health sensor event
const healthEvent = createHealthEvent(10208); // Normalized to 1 (healthy)
// Returns: { type: 'HEALTH_RECOVERED_EMPTY', health: 1, data: { value: 1 }, timestamp: '...' }
```

## Integration with MQTT

To integrate with MQTT, you can map MQTT messages to XState events:

```javascript
mqttClient.on('message', (topic, payload) => {
  const data = JSON.parse(payload.toString());
  
  if (topic.includes('sensors/body')) {
    const value = parseInt(data.value || data);
    service.send(createBodyEvent(value));
  } else if (topic.includes('sensors/health')) {
    const value = parseInt(data.value || data);
    // Health events need special handling for recovery transitions
    const healthValue = value === 0 ? 0 : 1;
    
    if (healthValue === 0) {
      service.send({ type: 'HEALTH_UNHEALTHY', health: 0, data: { value: 0 } });
    } else {
      // Need to check body sensor state to determine recovery event type
      const bodyValue = getLastBodySensorValue(); // Your implementation
      if (bodyValue === 1) {
        service.send({ type: 'HEALTH_RECOVERED_OCCUPIED', health: 1, body: 1 });
      } else {
        service.send({ type: 'HEALTH_RECOVERED_EMPTY', health: 1, body: 0 });
      }
    }
  }
});
```

## Visualization

You can visualize this state machine using:
- [XState Viz](https://xstate.js.org/viz/) - Online visualizer
- [Stately Viz](https://stately.ai/viz) - Advanced visualization tool

Import the JSON file or use the JavaScript machine definition.

## Notes

- Health sensor values are normalized: `0` = unhealthy, any non-zero = healthy (`1`)
- The 30-second delays use XState's `after` transitions
- Context stores `lastBodyDetectionTime` for inactivity timeout calculations
- All timing is in milliseconds (30000ms = 30 seconds)

