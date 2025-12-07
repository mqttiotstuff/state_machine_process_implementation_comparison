"""
State machine engine that integrates with payload ingester and state machine.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import threading
from .state_machine import StateMachine, StateMachineError
from .timer_manager import TimerManager


class StateMachineEngine:
    """Engine that processes MQTT messages and maintains state machine state."""
    
    def __init__(self, state_machine: StateMachine, ingester, inactivity_timeout_seconds: int = 300, empty_delay_seconds: int = 30, on_timeout_callback=None, on_empty_delay_callback=None):
        """Initialize the state machine engine.
        
        Args:
            state_machine: The state machine instance
            ingester: The payload ingester
            inactivity_timeout_seconds: Timeout in seconds for inactivity (default: 300 = 5 minutes)
            empty_delay_seconds: Delay in seconds before transitioning to EMPTY when sensor reports 0 (default: 30 seconds)
            on_timeout_callback: Optional callback function(state_change_info) called when timeout triggers
            on_empty_delay_callback: Optional callback function(state_change_info) called when empty delay triggers
        """
        self.state_machine = state_machine
        self.ingester = ingester
        self.message_history: List[Dict[str, Any]] = []
        self.inactivity_timeout = inactivity_timeout_seconds
        self.empty_delay = empty_delay_seconds
        # Generic context storage - initialized from state machine context_variables
        self.context: Dict[str, Any] = state_machine.context_variables.copy() if state_machine.context_variables else {}
        # Ensure pending_empty_transition exists (commonly used flag)
        if 'pending_empty_transition' not in self.context:
            self.context['pending_empty_transition'] = False
        # Use RLock (reentrant lock) to allow nested lock acquisitions from the same thread
        # This prevents deadlocks when methods that hold the lock call other methods that also need the lock
        self._lock = threading.RLock()
        self.on_timeout_callback = on_timeout_callback
        self.on_empty_delay_callback = on_empty_delay_callback
        
        # Initialize TimerManager with callback wrapper
        def timer_callback(timer_name: str, transition: Dict[str, Any]):
            """Handle timer-triggered transitions."""
            if timer_name == "inactivity_timeout" and self.on_timeout_callback:
                self.on_timeout_callback(transition)
            elif timer_name == "empty_delay" and self.on_empty_delay_callback:
                self.on_empty_delay_callback(transition)
        
        self.timer_manager = TimerManager(
            state_machine, 
            on_timer_callback=timer_callback,
            evaluation_context_creator=self._create_evaluation_context
        )
    
    def _get_timer_context(self) -> Dict[str, Any]:
        """Get context data for timer condition evaluation."""
        return {
            **self.context,  # Include all context variables
            'datetime': datetime,
            'now': datetime.now()
        }
    
    def _safe_get(self, obj: Any, key: str, default: Any = None) -> Any:
        """Safely get a value from either a dict or an object."""
        if isinstance(obj, dict):
            return obj.get(key, default)
        else:
            return getattr(obj, key, default)
    
    def _get_sensor_value(self, instance: Any, sensor_name: str, topic: str) -> Optional[int]:
        """Generic helper: Get sensor value from instance (works with both dict and dataclass)."""
        # Try direct attribute/key first
        value = self._safe_get(instance, sensor_name)
        if value is not None:
            return int(value)
        
        # Try data.value if sensor name is in topic
        if sensor_name in topic:
            data = self._safe_get(instance, 'data', {})
            if isinstance(data, dict):
                value = data.get('value')
                if value is not None:
                    return int(value)
        
        return None
    
    def _is_sensor_event(self, instance: Any, sensor_name: str, value: int, topic: str) -> bool:
        """Generic helper: Check if instance is a sensor event with the specified value."""
        sensor_value = self._get_sensor_value(instance, sensor_name, topic)
        return sensor_value == value
    
    def _matches_topic_pattern(self, topic: str, instance: Any, pattern: str) -> bool:
        """Generic helper: Check if topic or instance topic matches a pattern."""
        if pattern in topic:
            return True
        instance_topic = self._safe_get(instance, 'topic', '')
        if instance_topic and pattern in str(instance_topic):
            return True
        return False
    
    def _is_timer_trigger(self, event: Any, trigger_names: list) -> bool:
        """Generic helper: Check if event is a timer trigger."""
        trigger = self._safe_get(event, 'trigger')
        return trigger in trigger_names if trigger else False
    
    def _is_health_unhealthy(self, health_value: int) -> bool:
        """Generic helper: Check if health value is unhealthy.
        
        Uses configurable threshold from context if available, otherwise defaults to 0.
        
        Args:
            health_value: Health value (e.g., free memory in bytes)
            
        Returns:
            True if health is unhealthy (0 or below threshold), False otherwise
        """
        if health_value == 0:
            return True  # Critical - value is 0
        
        # Check if there's a threshold configured in context
        threshold = self.context.get('min_healthy_memory_bytes')
        if threshold is not None and health_value < threshold:
            return True  # Below threshold
        
        return False
    
    def _create_evaluation_context(self, instance: Any, topic: str = "") -> Dict[str, Any]:
        """Create an evaluation context with helper functions for transition conditions."""
        return {
            'is_sensor_event': lambda sensor, val: self._is_sensor_event(instance, sensor, val, topic),
            'get_sensor_value': lambda sensor: self._get_sensor_value(instance, sensor, topic),
            'matches_topic': lambda pattern: self._matches_topic_pattern(topic, instance, pattern),
            'is_timer': lambda *triggers: self._is_timer_trigger(instance, list(triggers)),
            'is_health_unhealthy': lambda: self._is_health_unhealthy(self._get_sensor_value(instance, 'health', topic) or 0),
        }
    
    def _get_action_context(self, topic: str, instance: Any, transition: Dict[str, Any]) -> Dict[str, Any]:
        """Get context data for action condition evaluation."""
        return {
            'topic': topic,
            'instance': instance,
            'transition': transition,
            'hasattr': hasattr,
            'isinstance': isinstance,
            'getattr': getattr,
            'safe_get': lambda obj, key, default=None: self._safe_get(obj, key, default),
            'is_sensor_event': lambda sensor, val: self._is_sensor_event(instance, sensor, val, topic),
            'get_sensor_value': lambda sensor: self._get_sensor_value(instance, sensor, topic),
            'matches_topic': lambda pattern: self._matches_topic_pattern(topic, instance, pattern),
            'is_timer': lambda *triggers: self._is_timer_trigger(instance, list(triggers)),
            'datetime': datetime,
            'now': datetime.now(),
            'state': self.state_machine.current_state,
            **self.context  # Include all context variables
        }
    
    def _execute_transition_actions(self, transition: Dict[str, Any], topic: str, instance: Any):
        """Execute actions defined for a transition."""
        # Find the transition object to get its actions
        transition_obj = None
        for trans in self.state_machine.transitions:
            if (trans.from_state == transition.get('old_state') and 
                trans.to_state == transition.get('new_state')):
                transition_obj = trans
                break
        
        if not transition_obj or not transition_obj.actions:
            return
        
        # Execute actions using the generic action executor
        self._execute_actions(transition_obj.actions, topic, instance, transition)
    
    def _execute_event_handlers(self, topic: str, instance: Any, event_class_name: str):
        """Execute event handlers that match the event."""
        for handler in self.state_machine.event_handlers:
            # Check if event class matches
            if not self._matches_event_class(handler.event_class, event_class_name):
                continue
            
            # Check if condition matches
            if handler.condition:
                try:
                    eval_context = {
                        'topic': topic,
                        'instance': instance,
                        'event': instance,
                        'hasattr': hasattr,
                        'isinstance': isinstance,
                        'getattr': getattr,
                        'safe_get': lambda obj, key, default=None: self._safe_get(obj, key, default),
                        'is_sensor_event': lambda sensor, val: self._is_sensor_event(instance, sensor, val, topic),
                        'get_sensor_value': lambda sensor: self._get_sensor_value(instance, sensor, topic),
                        'matches_topic': lambda pattern: self._matches_topic_pattern(topic, instance, pattern),
                        'is_timer': lambda *triggers: self._is_timer_trigger(instance, list(triggers)),
                        'dict': dict,
                        'list': list,
                        'type': type,
                        'str': str,
                        'int': int,
                        'float': float,
                        'bool': bool,
                        'datetime': datetime,
                        'now': datetime.now(),
                        'state': self.state_machine.current_state,
                        **self.context  # Include all context variables
                    }
                    should_execute = eval(handler.condition, {"__builtins__": {}}, eval_context)
                    if not should_execute:
                        continue
                except Exception as e:
                    print(f"Error evaluating event handler condition '{handler.condition}': {e}", flush=True)
                    continue
            
            # Execute all actions for this handler
            self._execute_actions(handler.actions, topic, instance, None)
    
    def _matches_event_class(self, handler_class: str, event_class_name: str) -> bool:
        """Check if event class matches handler pattern."""
        if handler_class.startswith("*"):
            pattern = handler_class[1:]
            return event_class_name.endswith(pattern)
        elif handler_class.endswith("*"):
            pattern = handler_class[:-1]
            return event_class_name.startswith(pattern)
        else:
            return event_class_name == handler_class
    
    def _execute_actions(self, actions: List[Any], topic: str, instance: Any, transition: Optional[Dict[str, Any]]):
        """Execute a list of actions."""
        action_context = self._get_action_context(topic, instance, transition or {})
        
        with self._lock:
            for action in actions:
                # Check action condition if specified
                if action.condition:
                    try:
                        eval_context = {
                            **action_context,
                            'dict': dict,
                            'list': list,
                            'type': type,
                            'str': str,
                            'int': int,
                            'float': float,
                            'bool': bool,
                            'getattr': getattr,
                        }
                        should_execute = eval(action.condition, {"__builtins__": {}}, eval_context)
                        if not should_execute:
                            continue
                    except Exception as e:
                        print(f"Error evaluating action condition '{action.condition}': {e}", flush=True)
                        continue
                
                # Execute action based on type
                if action.type == "update_context":
                    # Update context variables
                    for key, value_expr in action.params.items():
                        try:
                            # Evaluate value expression if it's a string, otherwise use directly
                            if isinstance(value_expr, str):
                                eval_context = {
                                    **action_context,
                                    'dict': dict,
                                    'list': list,
                                    'type': type,
                                    'str': str,
                                    'int': int,
                                    'float': float,
                                    'bool': bool,
                                }
                                value = eval(value_expr, {"__builtins__": {}}, eval_context)
                            else:
                                value = value_expr
                            
                            # Update context variable generically
                            # Handle datetime values specially
                            if isinstance(value, datetime):
                                self.context[key] = value
                            elif value is None:
                                self.context[key] = None
                            elif key.endswith('_time') and isinstance(value, str) and value == "datetime.now()":
                                # Special case: datetime.now() expression
                                self.context[key] = datetime.now()
                            else:
                                self.context[key] = value
                        except Exception as e:
                            print(f"Error updating context '{key}': {e}", flush=True)
                
                elif action.type == "cancel_timer":
                    # Cancel specified timers
                    timer_names = action.params.get("timers", [])
                    for timer_name in timer_names:
                        self.timer_manager.cancel_timer(timer_name)
                
                elif action.type == "reset_timer":
                    # Reset specified timers
                    timer_names = action.params.get("timers", [])
                    for timer_name in timer_names:
                        self.timer_manager.reset_timer(timer_name, self._get_timer_context())
                
                elif action.type == "set_flag":
                    # Set flags (stored in context)
                    for flag_name, flag_value in action.params.items():
                        self.context[flag_name] = bool(flag_value)
                
                elif action.type == "trigger_transition":
                    # Trigger a transition manually
                    event_data = action.params.get("event", {})
                    event_class = action.params.get("event_class", "*Event")
                    # Add timestamp if not present
                    if isinstance(event_data, dict) and 'timestamp' not in event_data:
                        event_data['timestamp'] = datetime.now().isoformat()
                    # Create evaluation context for the triggered event
                    eval_context = self._create_evaluation_context(event_data, event_data.get('topic', topic))
                    transition = self.state_machine.process_event(event_data, event_class, eval_context)
                    if transition:
                        # Execute transition actions
                        self._execute_transition_actions(transition, topic, instance)
                        # Call callback if provided
                        callback_name = action.params.get("callback")
                        if callback_name == "on_empty_delay_callback" and self.on_empty_delay_callback:
                            try:
                                self.on_empty_delay_callback(transition)
                            except Exception as e:
                                print(f"Error in empty delay callback: {e}", flush=True)
                    return transition  # Return transition for potential use
    
    def process_message(self, topic: str, payload: str, timestamp: Optional[str] = None) -> Dict[str, Any]:
        """Process an incoming MQTT message."""
        result = {
            "type": None,
            "processed": False,
            "state_change": None,
            "transition": None,
            "error": None
        }
        
        try:
            ingest_result = self.ingester.ingest(topic, payload, timestamp)
            
            if not ingest_result.get("success"):
                result["error"] = ingest_result.get("error", "Unknown error")
                return result
            
            message_type = ingest_result.get("type")
            instance = ingest_result.get("instance")
            
            # Track old state before processing
            old_state_before = self.state_machine.current_state
            
            if message_type == "state":
                result["type"] = "state"
                
                # Execute event handlers for state messages that might match event handler conditions
                # (e.g., body sensor messages that come as state updates)
                event_class_name = "*Event"  # Use wildcard for state messages
                self._execute_event_handlers(topic, instance, event_class_name)
                
                # Try state evaluation first
                # For health sensor messages, only allow state evaluation if we're in UNKNOWN state
                # Health sensor shouldn't change state from EMPTY/OCCUPIED via state evaluation
                is_health_sensor = (
                    isinstance(instance, dict) and 
                    ('health' in instance.get('data', {}) or 'health' in str(instance.get('topic', '')) or 'health' in instance)
                )
                
                if is_health_sensor and self.state_machine.current_state not in [None, 'UNKNOWN']:
                    # Health sensor in EMPTY/OCCUPIED - skip state evaluation, only process as event if needed
                    state_change = None
                else:
                    state_change = self.state_machine.update_state(instance)
                result["state_change"] = state_change
                
                # Also try to process as event for transitions (e.g., health sensor can trigger transitions)
                # State updates should also be able to trigger transitions, but only for health-related transitions
                if isinstance(instance, dict):
                    # For health sensor, process as event to trigger transitions
                    if 'health' in instance.get('data', {}) or 'health' in str(instance.get('topic', '')) or 'health' in instance:
                        # Get health value and normalize it (low memory = unhealthy, sufficient memory = healthy)
                        health_value = instance.get('health', 0)
                        if health_value is None:
                            health_value = instance.get('data', {}).get('value', 0)
                        
                        # Check if memory is unhealthy (0 bytes or below threshold)
                        is_unhealthy = self._is_health_unhealthy(health_value)
                        health_normalized = 0 if is_unhealthy else 1
                        
                        # Log memory status for debugging
                        if is_unhealthy:
                            threshold = self.context.get('min_healthy_memory_bytes', 'N/A')
                            print(f"⚠️  Device memory low: {health_value} bytes free (threshold: {threshold} bytes)", flush=True)
                        
                        # Only process health sensor as event if:
                        # 1. We're in UNKNOWN state (can transition to EMPTY/OCCUPIED when health recovers)
                        # 2. We're in EMPTY/OCCUPIED and health=0 (can transition to UNKNOWN)
                        current_state = self.state_machine.current_state
                        should_process_health = False
                        
                        if current_state == 'UNKNOWN':
                            # In UNKNOWN state, only process if health recovered (health=1)
                            # But we need body sensor info to determine EMPTY vs OCCUPIED
                            # So we'll let the transition conditions handle it
                            should_process_health = True
                        elif current_state in ['EMPTY', 'OCCUPIED']:
                            # In EMPTY/OCCUPIED, only process if health=0 (device unhealthy)
                            should_process_health = (health_normalized == 0)
                        
                        if should_process_health:
                            # Create a normalized health instance for transition matching
                            normalized_instance = instance.copy()
                            normalized_instance['health'] = health_normalized
                            if 'data' in normalized_instance:
                                normalized_instance['data'] = normalized_instance['data'].copy()
                                normalized_instance['data']['value'] = health_normalized
                            
                            event_class_name = "*Event"  # Use wildcard to match any event transition
                            eval_context = self._create_evaluation_context(normalized_instance, topic)
                            transition = self.state_machine.process_event(normalized_instance, event_class_name, eval_context)
                            if transition:
                                result["transition"] = transition
                                result["processed"] = True
                                
                                # Handle timer management for health transitions
                                # Health transitions should not reset presence timers
                                is_health_transition = True
                                
                                # If transitioned to OCCUPIED from UNKNOWN (health recovered), preserve timers
                                if transition.get('new_state') == 'OCCUPIED' and transition.get('old_state') == 'UNKNOWN':
                                    with self._lock:
                                        # Health recovered - if we have a body detection time, keep it
                                        # Otherwise, set it now since we're transitioning to OCCUPIED
                                        if self.context.get('last_body_detection_time') is None:
                                            self.context['last_body_detection_time'] = datetime.now()
                                        # Start inactivity timer if needed
                                        if self._should_start_inactivity_timer():
                                            self.timer_manager.reset_timer("inactivity_timeout", self._get_timer_context())
                                # If transitioned to UNKNOWN (health issue), preserve timers for recovery
                                elif transition.get('new_state') == 'UNKNOWN':
                                    # Keep timers so we can resume when health recovers
                                    pass
                                # If transitioned away from OCCUPIED to EMPTY due to health, don't reset timers
                                # (This shouldn't happen, but handle it just in case)
                                
                            else:
                                result["processed"] = state_change is not None
                        else:
                            # Health sensor message but no valid transition - just process as state update
                            result["processed"] = state_change is not None
                    else:
                        result["processed"] = state_change is not None
                else:
                    result["processed"] = state_change is not None
                
            elif message_type == "event":
                result["type"] = "event"
                # Get event class name - handle both dataclass instances and dicts
                if hasattr(instance, '__class__') and not isinstance(instance, dict):
                    event_class_name = instance.__class__.__name__
                elif isinstance(instance, dict):
                    # For dict instances, use a generic event class name
                    if 'body' in str(instance.get('topic', '')):
                        event_class_name = "SensorsBodyEvent"
                    else:
                        event_class_name = "*Event"
                else:
                    event_class_name = "*Event"
                
                # Execute event handlers before processing transition
                self._execute_event_handlers(topic, instance, event_class_name)
                
                # Create evaluation context with helper functions for transition conditions
                evaluation_context = self._create_evaluation_context(instance, topic)
                
                # Process event for transitions
                transition = self.state_machine.process_event(instance, event_class_name, evaluation_context)
                result["transition"] = transition
                result["processed"] = transition is not None
                
                # Get transition from result to handle all code paths
                transition = result.get("transition")
                
                # Handle state changes and timer management for transitions
                if transition:
                    old_state = transition.get('old_state')
                    new_state = transition.get('new_state')
                    
                    # Stop timers for old state, start timers for new state
                    if old_state and new_state and old_state != new_state:
                        self.timer_manager.stop_timers_for_state(old_state)
                        if new_state:
                            self.timer_manager.start_timers_for_state(new_state, self._get_timer_context())
                    
                    # Execute transition actions from state machine description
                    self._execute_transition_actions(transition, topic, instance)
            
            self.message_history.append({
                "topic": topic,
                "type": message_type,
                "timestamp": timestamp,
                "result": result.copy()
            })
            
        except StateMachineError as e:
            import traceback
            result["error"] = str(e)
            print(f"❌ StateMachineError in process_message: {e}", flush=True)
            traceback.print_exc()
        except Exception as e:
            import traceback
            result["error"] = f"Unexpected error: {str(e)}"
            print(f"❌ Unexpected error in process_message: {e}", flush=True)
            traceback.print_exc()
        
        return result
    
    def get_current_state(self) -> Optional[str]:
        """Get the current state of the state machine."""
        return self.state_machine.current_state
    
    def get_state_info(self) -> Dict[str, Any]:
        """Get current state machine information."""
        info = self.state_machine.get_state_info()
        info["message_count"] = len(self.message_history)
        return info
    
    def get_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get message processing history."""
        if limit:
            return self.message_history[-limit:]
        return self.message_history.copy()
    
    def reset(self):
        """Reset the state machine to initial state."""
        with self._lock:
            self.timer_manager.cancel_all_timers()
            # Reset context variables to initial values from state machine config
            self.context = self.state_machine.context_variables.copy() if self.state_machine.context_variables else {}
            if 'pending_empty_transition' not in self.context:
                self.context['pending_empty_transition'] = False
        self.state_machine.reset()
        self.message_history.clear()
    
    def get_inactivity_info(self) -> Dict[str, Any]:
        """Get information about inactivity timeout."""
        last_detection_time = self.context.get('last_body_detection_time')
        
        # Try to get info from timer manager first
        timer_info = self.timer_manager.get_timer_info("inactivity_timeout")
        if timer_info.get("active"):
            return {
                "last_detection": last_detection_time.isoformat() if last_detection_time else None,
                "elapsed_seconds": timer_info.get("elapsed_seconds", 0),
                "remaining_seconds": timer_info.get("remaining_seconds", 0),
                "timeout_seconds": timer_info.get("duration_seconds", self.empty_delay)
            }
        
        # Fallback to manual calculation if timer not active
        with self._lock:
            if last_detection_time:
                elapsed = (datetime.now() - last_detection_time).total_seconds()
                # Use empty_delay (30 seconds) as the timeout period
                remaining = max(0, self.empty_delay - elapsed)
                return {
                    "last_detection": last_detection_time.isoformat(),
                    "elapsed_seconds": elapsed,
                    "remaining_seconds": remaining,
                    "timeout_seconds": self.empty_delay
                }
            return {
                "last_detection": None,
                "elapsed_seconds": None,
                "remaining_seconds": None,
                "timeout_seconds": self.empty_delay
            }
