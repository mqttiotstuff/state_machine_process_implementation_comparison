#!/usr/bin/env python3
"""
State Machine Runner: bedroom_presence_monitor

This script connects to MQTT, listens to topics from home/esp04,
and publishes state changes to analysis/bedroom_presence_monitor.
"""

import json
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime

# Add local modules to path
sys.path.insert(0, str(Path(__file__).parent))

import paho.mqtt.client as mqtt
from lib_state_machine import (
    StateMachineEngine,
    create_state_machine_from_dict,
    create_state_machine,
    compile_state_machine,
    compile_all_expressions,
    ActionContext,
    validate_state_machine_actions,
    Action,
    actions,
)


class StateMachineMQTTClient:
    """MQTT client that processes messages through state machine."""
    
    def __init__(
        self,
        state_machine_config: dict,
        main_topics: list,
        mqtt_broker: str,
        mqtt_port: int,
        mqtt_username: Optional[str] = None,
        mqtt_password: Optional[str] = None,
        compiled_state_machine=None  # Optional: use pre-compiled state machine
    ):
        self.state_machine_config = state_machine_config
        self.main_topics = main_topics
        self.mqtt_broker = mqtt_broker
        self.mqtt_port = mqtt_port
        self.mqtt_username = mqtt_username
        self.mqtt_password = mqtt_password
        self.state_machine_name = "bedroom_presence_monitor"
        
        # Import and initialize ingesters from local modules
        self.ingesters = {}
        from home_esp04.ingester import HomeEsp04PayloadIngester

        # The ingester can work without a database (db parameter is ignored)
        self.ingesters["home/esp04"] = HomeEsp04PayloadIngester(None, "home/esp04")
        
        # Use compiled state machine if provided, otherwise create from config
        if compiled_state_machine:
            self.state_machine = compiled_state_machine
            print("✓ Using pre-compiled state machine with optimized expressions", flush=True)
        else:
            self.state_machine = create_state_machine_from_dict(state_machine_config)
        
        # Create engines for each main topic with timeout callback
        self.engines = {}
        for main_topic, ingester in self.ingesters.items():
            def create_timeout_callback(topic):
                def on_timeout(transition_info):
                    """Callback when inactivity timeout triggers a transition"""
                    engine = self.engines[topic]
                    state_info = {
                        "state_machine": self.state_machine_name,
                        "current_state": engine.get_current_state(),
                        "timestamp": datetime.now().isoformat(),
                        "change": transition_info,
                        "topic": "timeout/inactivity",
                        "inactivity_info": None
                    }
                    state_payload = json.dumps(state_info, indent=2)
                    self.client.publish(self.state_topic, state_payload, qos=1, retain=False)
                    print(f"⏰ Inactivity timeout reached (30 seconds without movement)", flush=True)
                    print(f"📤 Published state change to {self.state_topic}: {transition_info.get('old_state')} -> {transition_info.get('new_state')}", flush=True)
                return on_timeout
            
            timeout_callback = create_timeout_callback(main_topic)
            
            def create_empty_delay_callback(topic):
                def on_empty_delay(transition_info):
                    """Callback when empty delay triggers a transition"""
                    engine = self.engines[topic]
                    state_info = {
                        "state_machine": self.state_machine_name,
                        "current_state": engine.get_current_state(),
                        "timestamp": datetime.now().isoformat(),
                        "change": transition_info,
                        "topic": "delay/empty",
                        "inactivity_info": None
                    }
                    state_payload = json.dumps(state_info, indent=2)
                    self.client.publish(self.state_topic, state_payload, qos=1, retain=False)
                    print(f"⏳ Empty transition after delay (30s without movement)", flush=True)
                    print(f"📤 Published state change to {self.state_topic}: {transition_info.get('old_state')} -> {transition_info.get('new_state')}", flush=True)
                return on_empty_delay
            
            empty_delay_callback = create_empty_delay_callback(main_topic)
            self.engines[main_topic] = StateMachineEngine(
                self.state_machine, 
                ingester,
                inactivity_timeout_seconds=30,  # 30 seconds - same as empty delay
                empty_delay_seconds=30,  # 30 seconds delay before transitioning to EMPTY
                on_timeout_callback=timeout_callback,
                on_empty_delay_callback=empty_delay_callback
            )
        
        # MQTT client
        self.client = mqtt.Client(client_id=f"statemachine_{self.state_machine_name}")
        if mqtt_username:
            self.client.username_pw_set(mqtt_username, mqtt_password)
        
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        
        # State publishing topic
        self.state_topic = f"analysis/{self.state_machine_name}"
    
    def on_connect(self, client, userdata, flags, rc):
        """Called when connected to MQTT broker."""
        if rc == 0:
            print(f"✓ Connected to MQTT broker {self.mqtt_broker}:{self.mqtt_port}")
            print(f"  Current state: {self.engines['home/esp04'].get_current_state()}")
            
            # Subscribe to all topics
            topics_to_subscribe = ["home/esp04/sensors/health", "home/esp04/sensors/body"]
            for topic in topics_to_subscribe:
                client.subscribe(topic, qos=1)
                print(f"  Subscribed to: {topic}")
        else:
            print(f"✗ Failed to connect to MQTT broker, return code {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        """Called when disconnected from MQTT broker."""
        print(f"Disconnected from MQTT broker (rc={rc})")
    
    def on_message(self, client, userdata, msg):
        """Called when a message is received."""
        topic = msg.topic
        payload = msg.payload.decode('utf-8')
        timestamp = datetime.now().isoformat()
        
        print(f"📥 Received message on {topic}: {payload}", flush=True)
        
        # Find which main topic this belongs to
        main_topic = None
        for mt in self.main_topics:
            if topic.startswith(mt):
                main_topic = mt
                break
        
        if main_topic is None:
            print(f"⚠ Warning: Topic {topic} does not match any main topic", flush=True)
            return
        
        # Process message through state machine engine
        try:
            engine = self.engines[main_topic]
            old_state = engine.get_current_state()
            result = engine.process_message(topic, payload, timestamp)
            new_state = engine.get_current_state()
            
            print(f"  Processed: type={result.get('type')}, processed={result.get('processed')}, error={result.get('error')}", flush=True)
            print(f"  State: {old_state} -> {new_state}", flush=True)
        except Exception as e:
            import traceback
            print(f"❌ ERROR processing message on {topic}: {e}", flush=True)
            print(f"Traceback:", flush=True)
            traceback.print_exc()
            return
        
        # Show status info
        if new_state == "OCCUPIED":
            inactivity_info = engine.get_inactivity_info()
            if inactivity_info.get("remaining_seconds") is not None:
                remaining_secs = inactivity_info["remaining_seconds"]
                print(f"  ⏱ Inactivity timeout: {remaining_secs:.1f} seconds remaining", flush=True)
            # Check if empty delay is pending
            with engine._lock:
                if engine.context.get('pending_empty_transition', False):
                    print(f"  ⏳ Empty transition delayed: {engine.empty_delay}s (waiting for movement...)", flush=True)
        
        # Check if state changed
        if result.get("state_change") or result.get("transition"):
            transition = result.get("state_change") or result.get("transition")
            # Check if this was a timeout transition
            if isinstance(transition, dict):
                event_topic = transition.get("event", "")
                event_topic_str = str(transition.get("event", ""))
                if "timeout" in event_topic_str or "timeout" in str(transition):
                    print(f"  ⏰ Inactivity timeout reached (30 seconds without movement)", flush=True)
            
            # Publish state change
            state_info = {
                "state_machine": "bedroom_presence_monitor",
                "current_state": engine.get_current_state(),
                "timestamp": timestamp,
                "change": transition,
                "topic": topic,
                "inactivity_info": engine.get_inactivity_info() if new_state == "OCCUPIED" else None
            }
            
            state_payload = json.dumps(state_info, indent=2)
            self.client.publish(self.state_topic, state_payload, qos=1, retain=False)
            print(f"📤 Published state change to {self.state_topic}: {old_state} -> {new_state}", flush=True)
        else:
            print(f"  No state change (stayed in {new_state})", flush=True)
    
    def run(self):
        """Connect and run the MQTT client."""
        try:
            print(f"Connecting to MQTT broker {self.mqtt_broker}:{self.mqtt_port}...")
            self.client.connect(self.mqtt_broker, self.mqtt_port, keepalive=60)
            print(f"State machine '{self.state_machine_name}' running. Listening for messages...")
            print(f"State changes will be published to: {self.state_topic}")
            self.client.loop_forever()
        except KeyboardInterrupt:
            print("\nShutting down...")
            self.client.disconnect()
        except Exception as e:
            print(f"Error: {e}")
            self.client.disconnect()


def create_helper_functions():
    """Create helper functions for expression compilation.
    
    These functions match the signatures expected by the compiler.
    The actual implementation will use StateMachineEngine methods at runtime.
    """
    def is_sensor_event(instance, sensor, val, topic):
        """Check if instance is a sensor event with the specified value."""
        # This will be replaced by StateMachineEngine._is_sensor_event at runtime
        if isinstance(instance, dict):
            return instance.get(sensor) == val or instance.get('data', {}).get('value') == val
        return getattr(instance, sensor, None) == val
    
    def get_sensor_value(instance, sensor, topic):
        """Get sensor value from instance."""
        if isinstance(instance, dict):
            return instance.get(sensor) or instance.get('data', {}).get('value')
        return getattr(instance, sensor, None)
    
    def matches_topic(instance, pattern, topic):
        """Check if topic matches pattern."""
        if isinstance(instance, dict):
            instance_topic = instance.get('topic', '')
        else:
            instance_topic = getattr(instance, 'topic', '')
        return pattern in topic or pattern in str(instance_topic)
    
    def is_timer(instance, *triggers):
        """Check if instance is a timer trigger."""
        if isinstance(instance, dict):
            trigger = instance.get('trigger')
        else:
            trigger = getattr(instance, 'trigger', None)
        return trigger in triggers if trigger else False
    
    return {
        'is_sensor_event': is_sensor_event,
        'get_sensor_value': get_sensor_value,
        'matches_topic': matches_topic,
        'is_timer': is_timer,
        'datetime': datetime,
    }


def build_state_machine_with_dsl():
    """Build the state machine using DSL."""
    helper_functions = create_helper_functions()
    
    # Define context variables (business-specific configuration)
    context_variables = {
        "min_healthy_memory_bytes": 2000,  # 2KB minimum - device unhealthy if below this
        "pending_empty_transition": False,  # Flag for empty delay timer
        "last_body_detection_time": None,   # Track last body detection for inactivity timeout
    }
    
    sm = create_state_machine(
        name="bedroom_presence_monitor",
        main_topic="home/esp04",
        helper_functions=helper_functions,
        context_variables=context_variables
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
        actions=actions(
            Action.set_flag(pending_empty_transition=False)
                .when("not matches_topic('health')"),
            Action.cancel_timer("empty_delay")
                .when("not matches_topic('health')"),
            Action.update_context(last_body_detection_time="datetime.now()"),
            Action.reset_timer("inactivity_timeout")
                .when("not matches_topic('health')")
        )
    )
    
    sm.add_transition(
        from_state="OCCUPIED",
        to_state="EMPTY",
        event_class="*Event",
        condition="is_timer('inactivity_timeout', 'empty_delay', 'immediate_empty')",
        description="Transition to empty triggered by timer",
        timer_name="",  # Allow both inactivity_timeout and empty_delay to trigger
        actions=actions(
            Action.set_flag(pending_empty_transition=False),
            Action.update_context(last_body_detection_time=None)
        )
    )
    
    sm.add_transition(
        from_state="EMPTY",
        to_state="UNKNOWN",
        event_class="*Event",
        condition="is_sensor_event('health', 0)",
        description="Device memory low (< 2KB free) - cannot trust sensor readings"
    )
    
    sm.add_transition(
        from_state="OCCUPIED",
        to_state="UNKNOWN",
        event_class="*Event",
        condition="is_sensor_event('health', 0)",
        description="Device memory low (< 2KB free) - cannot trust sensor readings"
    )
    
    sm.add_transition(
        from_state="UNKNOWN",
        to_state="EMPTY",
        event_class="*Event",
        condition="is_sensor_event('health', 1) and (get_sensor_value('body') is None or is_sensor_event('body', 0))",
        description="Device memory recovered (>= 2KB free), bedroom is empty"
    )
    
    sm.add_transition(
        from_state="UNKNOWN",
        to_state="OCCUPIED",
        event_class="*Event",
        condition="is_sensor_event('health', 1) and is_sensor_event('body', 1)",
        description="Device memory recovered (>= 2KB free), bedroom is occupied",
        actions=actions(
            Action.update_context(
                last_body_detection_time="datetime.now() if last_body_detection_time is None else last_body_detection_time"
            ),
            Action.reset_timer("inactivity_timeout")
        )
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
        actions=actions(
            Action.set_flag(pending_empty_transition=False),
            Action.cancel_timer("empty_delay"),
            Action.update_context(last_body_detection_time="datetime.now()"),
            Action.reset_timer("inactivity_timeout")
                .when("state == 'OCCUPIED' and not pending_empty_transition")
        )
    )
    
    sm.add_event_handler(
        event_class="*Event",
        condition="is_sensor_event('body', 0)",
        description="Body sensor no movement (body=0)",
        actions=actions(
            # If already waiting for empty transition, trigger it immediately
            Action.set_flag(pending_empty_transition=False)
                .when("state == 'OCCUPIED' and pending_empty_transition"),
            Action.cancel_timer("empty_delay")
                .when("state == 'OCCUPIED' and pending_empty_transition"),
            Action.trigger_transition(
                event={"topic": "delay/empty", "body": 0, "data": {"value": 0}, "trigger": "immediate_empty"},
                event_class="*Event",
                callback="on_empty_delay_callback"
            ).when("state == 'OCCUPIED' and pending_empty_transition"),
            # First body=0 event: start delay timer
            Action.set_flag(pending_empty_transition=True)
                .when("state == 'OCCUPIED' and not pending_empty_transition"),
            Action.cancel_timer("inactivity_timeout")
                .when("state == 'OCCUPIED' and not pending_empty_transition"),
            Action.reset_timer("empty_delay")
                .when("state == 'OCCUPIED' and not pending_empty_transition"),
            # Not in OCCUPIED: cleanup timers
            Action.cancel_timer(["empty_delay", "inactivity_timeout"])
                .when("state != 'OCCUPIED'"),
            Action.update_context(last_body_detection_time=None)
                .when("state != 'OCCUPIED'"),
            Action.set_flag(pending_empty_transition=False)
                .when("state != 'OCCUPIED'")
        )
    )
    
    return sm


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Bedroom Presence State Machine Monitor")
    parser.add_argument("--broker", default="192.168.4.16", help="MQTT broker hostname")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--username", help="MQTT username")
    parser.add_argument("--password", help="MQTT password")
    
    args = parser.parse_args()
    
    # Build state machine using DSL
    print("Building state machine using DSL...", flush=True)
    sm_dsl = build_state_machine_with_dsl()
    
    # Convert to dict format for backward compatibility with builder
    state_machine_config = sm_dsl.to_dict()
    
    # Validate actions before compilation
    print("Validating actions...", flush=True)
    validation = validate_state_machine_actions(state_machine_config)
    if not validation['valid']:
        print("⚠️  Action validation errors:", flush=True)
        for error in validation['errors']:
            print(f"  - {error}", flush=True)
        print("  Continuing anyway (errors may cause runtime issues)...", flush=True)
    else:
        print("✓ All actions validated successfully!", flush=True)
    
    # Create state machine from dict (builder creates the StateMachine object)
    state_machine = create_state_machine_from_dict(state_machine_config)
    
    # Compile ALL expressions for maximum performance
    print("Compiling all expressions for optimal performance...", flush=True)
    helper_functions = create_helper_functions()
    
    # First compile transition conditions (basic compilation)
    state_machine = compile_state_machine(state_machine, helper_functions)
    
    # Then compile everything else (enhanced compilation)
    state_machine = compile_all_expressions(state_machine, helper_functions)
    
    # Count compiled elements
    compiled_transitions = sum(1 for t in state_machine.transitions 
                              if hasattr(t, 'compiled_condition') and t.compiled_condition)
    compiled_actions = sum(
        sum(1 for a in (getattr(t, 'actions', []) or [])
            if hasattr(a, 'compiled_condition') and getattr(a, 'compiled_condition', None))
        for t in state_machine.transitions
    )
    compiled_handlers = sum(1 for h in state_machine.event_handlers
                           if hasattr(h, 'compiled_condition') and getattr(h, 'compiled_condition', None))
    
    print(f"✓ State machine compiled successfully!", flush=True)
    print(f"  - {compiled_transitions} transition conditions compiled", flush=True)
    print(f"  - {compiled_actions} action conditions compiled", flush=True)
    print(f"  - {compiled_handlers} event handler conditions compiled", flush=True)
    print(f"  - All timer conditions compiled", flush=True)
    print(f"  - All value expressions compiled", flush=True)
    
    # Create client with compiled state machine
    # Note: We pass the compiled state machine directly instead of config
    # The client will use it instead of creating a new one
    client = StateMachineMQTTClient(
        state_machine_config=state_machine_config,  # Still needed for metadata
        compiled_state_machine=state_machine,  # Pass compiled state machine
        main_topics=["home/esp04"],
        mqtt_broker=args.broker,
        mqtt_port=args.port,
        mqtt_username=args.username,
        mqtt_password=args.password
    )
    
    client.run()


if __name__ == "__main__":
    main()
