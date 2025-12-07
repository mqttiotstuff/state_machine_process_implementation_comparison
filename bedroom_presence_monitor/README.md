# State Machine: bedroom_presence_monitor

This state machine observes topics from: home/esp04

## Setup

1. Run the setup script to create a virtual environment and install dependencies:
```bash
./setup.sh
```

This will:
- Create a `.venv` virtual environment in the project directory
- Install all required dependencies (paho-mqtt) in the virtual environment
- Keep your system Python clean

2. Configure MQTT broker settings in `main.py` if needed

## Running

### Option 1: Use the run script (recommended)
```bash
./run.sh
```

This automatically activates the virtual environment and runs the state machine.

### Option 2: Manual activation
```bash
source .venv/bin/activate
python main.py
deactivate  # When done
```

## State Publishing

State changes are published to: `analysis/bedroom_presence_monitor`

The published message format:
```json
{
    "state_machine": "bedroom_presence_monitor",
    "current_state": "state_name",
    "timestamp": "ISO timestamp",
    "change": {
        "old_state": "previous_state",
        "new_state": "current_state",
        "trigger": "state_evaluation" or "event"
    },
    "topic": "mqtt/topic/that/triggered/change"
}
```

## State Machine Behavior

### Sensor Characteristics
The body sensor only detects **movement**, not continuous presence. It sends:
- `1` when movement is detected
- `0` when no movement is detected (but person might still be present)

### State Transitions

1. **EMPTY → OCCUPIED**: When body sensor detects movement (`1`)
   - Immediately transitions to OCCUPIED
   - Starts 5-minute inactivity timer

2. **OCCUPIED → EMPTY**: Three scenarios:
   - **Delayed Transition**: When sensor sends `0` (no movement), waits 30 seconds before transitioning to EMPTY
     - If movement is detected during the 30-second delay, the transition is cancelled and state remains OCCUPIED
     - This handles the case where someone is still but not moving
   - **Timeout Transition**: If no movement detected during the last 30 seconds → automatically transitions to EMPTY
   - **Immediate Transition**: If already in delay period and sensor confirms `0` again, transition proceeds

3. **Health-based transitions**: Device health issues trigger UNKNOWN state

### Timing Configuration
- **Empty Delay**: 30 seconds - delay before transitioning to EMPTY when sensor reports no movement
  - Prevents false EMPTY transitions when person is present but still
  - Timer resets if movement is detected during delay
- **Inactivity Timeout**: 30 seconds - checks if no movement detected during the last 30 seconds
  - Same duration as empty delay for consistency
  - Automatically transitions to EMPTY if no movement in last 30 seconds

## State Machine Configuration

```json
{
    "states": [
        {
            "name": "EMPTY",
            "description": "Bedroom is empty - no body detected",
            "initial": true
        },
        {
            "name": "OCCUPIED",
            "description": "Bedroom is occupied - body detected (movement-based detection)"
        },
        {
            "name": "UNKNOWN",
            "description": "Device health issue or no recent data"
        }
    ],
    "transitions": [
        {
            "from_state": "EMPTY",
            "to_state": "OCCUPIED",
            "event_class": "*Event",
            "condition": "hasattr(event, 'body') and event.body == 1",
            "description": "Body detected - bedroom becomes occupied"
        },
        {
            "from_state": "OCCUPIED",
            "to_state": "EMPTY",
            "event_class": "*Event",
            "condition": "hasattr(event, 'body') and event.body == 0",
            "description": "Body no longer detected - bedroom becomes empty"
        },
        {
            "from_state": "EMPTY",
            "to_state": "UNKNOWN",
            "event_class": "*Event",
            "condition": "hasattr(event, 'health') and event.health == 0",
            "description": "Device health issue detected"
        },
        {
            "from_state": "OCCUPIED",
            "to_state": "UNKNOWN",
            "event_class": "*Event",
            "condition": "hasattr(event, 'health') and event.health == 0",
            "description": "Device health issue detected while occupied"
        },
        {
            "from_state": "UNKNOWN",
            "to_state": "EMPTY",
            "event_class": "*Event",
            "condition": "hasattr(event, 'health') and event.health == 1 and (not hasattr(event, 'body') or event.body == 0)",
            "description": "Device recovered, bedroom is empty"
        },
        {
            "from_state": "UNKNOWN",
            "to_state": "OCCUPIED",
            "event_class": "*Event",
            "condition": "hasattr(event, 'health') and event.health == 1 and hasattr(event, 'body') and event.body == 1",
            "description": "Device recovered, bedroom is occupied"
        }
    ]
}
```
