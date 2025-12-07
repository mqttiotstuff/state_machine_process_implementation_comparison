"""
Example: Using the State Machine DSL

This example shows how to define a state machine using the Python DSL
instead of dictionary-based configuration.
"""

from statemachine_dsl import create_state_machine
from datetime import datetime


def build_bedroom_presence_monitor_dsl(helper_functions: dict):
    """Build the bedroom presence monitor using DSL."""
    
    sm = create_state_machine(
        name="bedroom_presence_monitor",
        main_topic="home/esp04",
        helper_functions=helper_functions
    )
    
    # Define states
    sm.add_state("EMPTY", description="Bedroom is empty - no body detected", initial=True)
    sm.add_state("OCCUPIED", description="Bedroom is occupied - body detected")
    sm.add_state("UNKNOWN", description="Device health issue or no recent data")
    
    # Define transitions
    sm.add_transition(
        from_state="EMPTY",
        to_state="OCCUPIED",
        event_class="*Event",
        condition="is_sensor_event('body', 1)",
        description="Body detected - bedroom becomes occupied",
        actions=[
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
                "type": "update_context",
                "params": {"last_body_detection_time": "datetime.now()"}
            },
            {
                "type": "reset_timer",
                "condition": "not matches_topic('health')",
                "params": {"timers": ["inactivity_timeout"]}
            }
        ]
    )
    
    sm.add_transition(
        from_state="OCCUPIED",
        to_state="EMPTY",
        event_class="*Event",
        condition="is_timer('inactivity_timeout', 'empty_delay', 'immediate_empty')",
        description="Transition to empty triggered by timer",
        actions=[
            {
                "type": "set_flag",
                "params": {"pending_empty_transition": False}
            },
            {
                "type": "update_context",
                "params": {"last_body_detection_time": None}
            }
        ]
    )
    
    sm.add_transition(
        from_state="EMPTY",
        to_state="UNKNOWN",
        event_class="*Event",
        condition="is_sensor_event('health', 0)",
        description="Device health issue detected"
    )
    
    sm.add_transition(
        from_state="OCCUPIED",
        to_state="UNKNOWN",
        event_class="*Event",
        condition="is_sensor_event('health', 0)",
        description="Device health issue detected while occupied"
    )
    
    sm.add_transition(
        from_state="UNKNOWN",
        to_state="EMPTY",
        event_class="*Event",
        condition="is_sensor_event('health', 1) and (get_sensor_value('body') is None or is_sensor_event('body', 0))",
        description="Device recovered, bedroom is empty"
    )
    
    sm.add_transition(
        from_state="UNKNOWN",
        to_state="OCCUPIED",
        event_class="*Event",
        condition="is_sensor_event('health', 1) and is_sensor_event('body', 1)",
        description="Device recovered, bedroom is occupied",
        actions=[
            {
                "type": "update_context",
                "params": {"last_body_detection_time": "datetime.now() if last_body_detection_time is None else last_body_detection_time"}
            },
            {
                "type": "reset_timer",
                "params": {"timers": ["inactivity_timeout"]}
            }
        ]
    )
    
    # Define timers
    sm.add_timer(
        name="inactivity_timeout",
        state="OCCUPIED",
        duration_seconds=30,
        trigger_transition="OCCUPIED->EMPTY",
        description="Inactivity timeout - transitions to EMPTY if no movement detected for 30 seconds",
        check_condition="timer_data.get('last_body_detection_time') is None or (now - timer_data.get('last_body_detection_time', now)).total_seconds() >= 30",
        event_data={
            "body": 0,
            "data": {"value": 0},
            "trigger": "inactivity_timeout"
        }
    )
    
    sm.add_timer(
        name="empty_delay",
        state="OCCUPIED",
        duration_seconds=30,
        trigger_transition="OCCUPIED->EMPTY",
        description="Empty delay - waits 30 seconds before transitioning to EMPTY when body sensor reports 0",
        check_condition="timer_data.get('pending_empty_transition', False) == True",
        event_data={
            "body": 0,
            "data": {"value": 0},
            "trigger": "empty_delay"
        }
    )
    
    # Define event handlers
    sm.add_event_handler(
        event_class="*Event",
        condition="is_sensor_event('body', 1)",
        description="Body sensor detected movement (body=1)",
        actions=[
            {
                "type": "set_flag",
                "params": {"pending_empty_transition": False}
            },
            {
                "type": "cancel_timer",
                "params": {"timers": ["empty_delay"]}
            },
            {
                "type": "update_context",
                "params": {"last_body_detection_time": "datetime.now()"}
            },
            {
                "type": "reset_timer",
                "condition": "state == 'OCCUPIED' and not pending_empty_transition",
                "params": {"timers": ["inactivity_timeout"]}
            }
        ]
    )
    
    sm.add_event_handler(
        event_class="*Event",
        condition="is_sensor_event('body', 0)",
        description="Body sensor no movement (body=0)",
        actions=[
            {
                "type": "set_flag",
                "condition": "state == 'OCCUPIED' and pending_empty_transition",
                "params": {"pending_empty_transition": False}
            },
            {
                "type": "cancel_timer",
                "condition": "state == 'OCCUPIED' and pending_empty_transition",
                "params": {"timers": ["empty_delay"]}
            },
            {
                "type": "trigger_transition",
                "condition": "state == 'OCCUPIED' and pending_empty_transition",
                "params": {
                    "event": {
                        "topic": "delay/empty",
                        "body": 0,
                        "data": {"value": 0},
                        "trigger": "immediate_empty"
                    },
                    "event_class": "*Event",
                    "callback": "on_empty_delay_callback"
                }
            },
            {
                "type": "set_flag",
                "condition": "state == 'OCCUPIED' and not pending_empty_transition",
                "params": {"pending_empty_transition": True}
            },
            {
                "type": "cancel_timer",
                "condition": "state == 'OCCUPIED' and not pending_empty_transition",
                "params": {"timers": ["inactivity_timeout"]}
            },
            {
                "type": "reset_timer",
                "condition": "state == 'OCCUPIED' and not pending_empty_transition",
                "params": {"timers": ["empty_delay"]}
            }
        ]
    )
    
    return sm


if __name__ == "__main__":
    # Example usage
    # Note: In real usage, helper_functions would come from StateMachineEngine
    helper_functions = {
        'is_sensor_event': lambda instance, sensor, val, topic: True,  # Placeholder
        'get_sensor_value': lambda instance, sensor, topic: None,  # Placeholder
        'matches_topic': lambda instance, pattern, topic: False,  # Placeholder
        'is_timer': lambda instance, *triggers: False,  # Placeholder
        'datetime': datetime,
    }
    
    sm = build_bedroom_presence_monitor_dsl(helper_functions)
    
    # Convert to dict format (for backward compatibility)
    config_dict = sm.to_dict()
    
    print("State Machine DSL Definition:")
    print(f"  Name: {config_dict['name']}")
    print(f"  Main Topic: {config_dict['main_topic']}")
    print(f"  States: {len(config_dict['states'])}")
    print(f"  Transitions: {len(config_dict['transitions'])}")
    print(f"  Timers: {len(config_dict['timers'])}")
    print(f"  Event Handlers: {len(config_dict['event_handlers'])}")
    print()
    print("✓ DSL definition created successfully!")
    print("✓ All expressions are compiled for optimal performance!")

