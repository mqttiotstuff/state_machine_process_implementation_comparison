"""
Generic timer manager for state machines.

This module provides a generic timer system that can be configured through
the state machine definition, allowing timers to be defined declaratively.
"""

from typing import Dict, Any, Optional, Callable
from datetime import datetime, timedelta
import threading
from .state_machine import StateMachine, Timer


class TimerManager:
    """Generic timer manager that handles timers based on state machine configuration."""
    
    def __init__(self, state_machine: StateMachine, on_timer_callback: Optional[Callable] = None, 
                 evaluation_context_creator: Optional[Callable[[Any, str], Dict[str, Any]]] = None):
        """Initialize the timer manager.
        
        Args:
            state_machine: The state machine instance
            on_timer_callback: Optional callback function(timer_name, transition_info) called when timer triggers
            evaluation_context_creator: Optional function(instance, topic) -> dict to create evaluation contexts
        """
        self.state_machine = state_machine
        self.on_timer_callback = on_timer_callback
        self.evaluation_context_creator = evaluation_context_creator
        self.active_timers: Dict[str, threading.Timer] = {}
        self.timer_data: Dict[str, Dict[str, Any]] = {}  # Store timer state (last_check, etc.)
        self._lock = threading.RLock()
    
    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate a condition expression."""
        if not condition:
            return True
        
        try:
            eval_context = {
                'hasattr': hasattr,
                'getattr': getattr,
                'isinstance': isinstance,
                'len': len,
                'bool': bool,
                'int': int,
                'float': float,
                'str': str,
                'dict': dict,
                'list': list,
                'type': type,
                **context
            }
            result = eval(condition, {"__builtins__": {}}, eval_context)
            return bool(result)
        except Exception as e:
            print(f"Error evaluating timer condition '{condition}': {e}", flush=True)
            return False
    
    def _trigger_timer(self, timer: Timer, context: Optional[Dict[str, Any]] = None):
        """Trigger a timer - create event and process transition."""
        with self._lock:
            # Check if timer should still trigger (state might have changed)
            if self.state_machine.current_state != timer.state:
                # State changed, cancel timer
                if timer.name in self.active_timers:
                    self.active_timers[timer.name].cancel()
                    del self.active_timers[timer.name]
                if timer.name in self.timer_data:
                    del self.timer_data[timer.name]
                return
            
            # Check condition if specified (use provided context or timer_data)
            # Note: check_condition is primarily for starting timers, not for preventing them from firing
            # If a timer has fired, it should trigger unless the state has changed
            # For timers that need to re-check conditions when firing, evaluate the condition
            if timer.check_condition:
                eval_context = {
                    'state': self.state_machine.current_state,
                    'timer_data': self.timer_data.get(timer.name, {}),
                    'datetime': datetime,
                    'now': datetime.now(),
                    **(context or {})
                }
                if not self._evaluate_condition(timer.check_condition, eval_context):
                    # Condition not met - reschedule the timer with updated context
                    # The check_condition should handle all timing logic generically
                    self._schedule_timer_check(timer, context)
                    return
            # If check_condition passes (or doesn't exist), proceed to trigger the transition
            
            # Create event from timer configuration
            timer_event = {
                'topic': f'timer/{timer.name}',
                'timestamp': datetime.now().isoformat(),
                **timer.event_data
            }
            
            print(f"⏰ Timer '{timer.name}' fired! Current state: {self.state_machine.current_state}", flush=True)
            print(f"   Timer event: {timer_event}", flush=True)
            
            # Try to find transition that matches this timer
            transition = None
            for trans in self.state_machine.transitions:
                if trans.from_state != self.state_machine.current_state:
                    continue
                
                print(f"   Checking transition: {trans.from_state} -> {trans.to_state} (event_class: {trans.event_class}, timer_name: {trans.timer_name}, condition: {trans.condition})", flush=True)
                
                # Check if transition is explicitly linked to this timer
                if trans.timer_name == timer.name:
                    print(f"   ✓ Transition matches by timer_name", flush=True)
                    # Create evaluation context if creator is available
                    eval_context = None
                    if self.evaluation_context_creator:
                        timer_topic = timer_event.get('topic', f'timer/{timer.name}')
                        eval_context = self.evaluation_context_creator(timer_event, timer_topic)
                    # Process the transition directly (timer_name match bypasses condition check)
                    transition = self.state_machine.process_event(timer_event, trans.event_class, eval_context)
                    if transition:
                        print(f"   ✓ Transition processed successfully: {transition}", flush=True)
                        break
                    else:
                        print(f"   ✗ Transition processing returned None", flush=True)
                    continue
                
                # Otherwise, check if event class matches and condition evaluates to True
                # Check event class match
                event_class_match = False
                if trans.event_class.startswith("*"):
                    pattern = trans.event_class[1:]
                    event_class_match = "*Event".endswith(pattern)  # Timer events are generic "*Event"
                elif trans.event_class.endswith("*"):
                    pattern = trans.event_class[:-1]
                    event_class_match = "*Event".startswith(pattern)
                else:
                    event_class_match = "*Event" == trans.event_class
                
                if event_class_match:
                    print(f"   ✓ Event class matches, evaluating condition...", flush=True)
                    # Create evaluation context with helper functions
                    eval_context = None
                    if self.evaluation_context_creator:
                        timer_topic = timer_event.get('topic', f'timer/{timer.name}')
                        eval_context = self.evaluation_context_creator(timer_event, timer_topic)
                        print(f"   Evaluation context created: {list(eval_context.keys())}", flush=True)
                    
                    # Check condition before processing to avoid multiple matches
                    if trans.condition:
                        try:
                            # Merge eval_context with base context for condition evaluation
                            condition_context = {
                                'event': timer_event,
                                'hasattr': hasattr,
                                'getattr': getattr,
                                'isinstance': isinstance,
                                'len': len,
                                'bool': bool,
                                'int': int,
                                'float': float,
                                'str': str,
                                'dict': dict,
                                'list': list,
                                'type': type,
                            }
                            if eval_context:
                                condition_context.update(eval_context)
                            
                            condition_result = eval(trans.condition, {"__builtins__": {}}, condition_context)
                            if not condition_result:
                                print(f"   ✗ Condition not met: {trans.condition}", flush=True)
                                continue
                            print(f"   ✓ Condition met: {trans.condition}", flush=True)
                        except Exception as e:
                            print(f"   ✗ Error evaluating condition '{trans.condition}': {e}", flush=True)
                            continue
                    
                    # Condition passed (or no condition), process the transition
                    # Use a direct state change to avoid checking all transitions
                    old_state = self.state_machine.current_state
                    if old_state == trans.from_state:
                        self.state_machine.current_state = trans.to_state
                        transition = {
                            "old_state": old_state,
                            "new_state": trans.to_state,
                            "event": "*Event",
                            "timestamp": timer_event.get('timestamp'),
                            "trigger": timer_event.get('trigger', timer.name)
                        }
                        self.state_machine.state_history.append(transition)
                        print(f"   ✓ Transition processed successfully: {transition}", flush=True)
                        break
                    else:
                        print(f"   ✗ State changed during processing (was {old_state}, now {self.state_machine.current_state})", flush=True)
                else:
                    print(f"   ✗ Event class does not match", flush=True)
            
            if not transition:
                print(f"   ✗ No matching transition found for timer '{timer.name}'", flush=True)
            
            # Clean up timer
            if timer.name in self.active_timers:
                del self.active_timers[timer.name]
            if timer.name in self.timer_data:
                del self.timer_data[timer.name]
            
            # Call callback if provided
            if transition and self.on_timer_callback:
                try:
                    self.on_timer_callback(timer.name, transition)
                except Exception as e:
                    print(f"Error in timer callback for '{timer.name}': {e}", flush=True)
    
    def _matches_transition(self, transition, event: Dict[str, Any]) -> bool:
        """Check if event matches transition condition."""
        if not transition.condition:
            return True
        
        try:
            context = {
                'event': event,
                'hasattr': hasattr,
                'getattr': getattr,
                'isinstance': isinstance,
                'len': len,
                'bool': bool,
                'int': int,
                'float': float,
                'str': str,
                'dict': dict,
                'list': list,
                'type': type,
            }
            result = eval(transition.condition, {"__builtins__": {}}, context)
            return bool(result)
        except Exception:
            return False
    
    def _schedule_timer_check(self, timer: Timer, context: Optional[Dict[str, Any]] = None):
        """Schedule a timer check."""
        with self._lock:
            # Cancel existing timer if any
            if timer.name in self.active_timers:
                self.active_timers[timer.name].cancel()
            
            # Store context for timer evaluation
            if context:
                self.timer_data[timer.name] = {
                    'started_at': datetime.now(),
                    'duration': timer.duration_seconds,
                    **context
                }
            else:
                self.timer_data[timer.name] = {
                    'started_at': datetime.now(),
                    'duration': timer.duration_seconds
                }
            
            # Schedule new timer with context
            timer_thread = threading.Timer(timer.duration_seconds, self._trigger_timer, args=(timer, context))
            timer_thread.daemon = True
            timer_thread.start()
            self.active_timers[timer.name] = timer_thread
    
    def start_timers_for_state(self, state_name: str, context: Optional[Dict[str, Any]] = None):
        """Start all timers that apply to the given state."""
        with self._lock:
            for timer in self.state_machine.timers:
                if timer.state == state_name:
                    # Check if timer should start (check_condition)
                    if timer.check_condition:
                        eval_context = {
                            'state': state_name,
                            'timer_data': self.timer_data.get(timer.name, {}),
                            'datetime': datetime,
                            'now': datetime.now(),
                            **(context or {})
                        }
                        if not self._evaluate_condition(timer.check_condition, eval_context):
                            continue  # Condition not met, don't start timer
                    
                    self._schedule_timer_check(timer, context)
    
    def stop_timers_for_state(self, state_name: str):
        """Stop all timers that apply to the given state."""
        with self._lock:
            timers_to_stop = [t for t in self.state_machine.timers if t.state == state_name]
            for timer in timers_to_stop:
                if timer.name in self.active_timers:
                    self.active_timers[timer.name].cancel()
                    del self.active_timers[timer.name]
                if timer.name in self.timer_data:
                    del self.timer_data[timer.name]
    
    def reset_timer(self, timer_name: str, context: Optional[Dict[str, Any]] = None):
        """Reset a specific timer (restart it)."""
        with self._lock:
            timer = next((t for t in self.state_machine.timers if t.name == timer_name), None)
            if timer and self.state_machine.current_state == timer.state:
                # Check reset condition if specified
                if timer.reset_condition:
                    eval_context = {
                        'state': self.state_machine.current_state,
                        'timer_data': self.timer_data.get(timer_name, {}),
                        'datetime': datetime,
                        'now': datetime.now(),
                        **(context or {})
                    }
                    if not self._evaluate_condition(timer.reset_condition, eval_context):
                        return  # Reset condition not met
                
                self._schedule_timer_check(timer, context)
    
    def cancel_timer(self, timer_name: str):
        """Cancel a specific timer."""
        with self._lock:
            if timer_name in self.active_timers:
                self.active_timers[timer_name].cancel()
                del self.active_timers[timer_name]
            if timer_name in self.timer_data:
                del self.timer_data[timer_name]
    
    def cancel_all_timers(self):
        """Cancel all active timers."""
        with self._lock:
            for timer in list(self.active_timers.values()):
                timer.cancel()
            self.active_timers.clear()
            self.timer_data.clear()
    
    def get_timer_info(self, timer_name: Optional[str] = None) -> Dict[str, Any]:
        """Get information about active timers."""
        with self._lock:
            if timer_name:
                if timer_name not in self.timer_data:
                    return {"active": False}
                data = self.timer_data[timer_name]
                if timer_name not in self.active_timers:
                    return {"active": False, **data}
                elapsed = (datetime.now() - data['started_at']).total_seconds()
                remaining = max(0, data['duration'] - elapsed)
                return {
                    "active": True,
                    "started_at": data['started_at'].isoformat(),
                    "elapsed_seconds": elapsed,
                    "remaining_seconds": remaining,
                    "duration_seconds": data['duration']
                }
            else:
                # Return info for all timers
                result = {}
                for name in self.timer_data.keys():
                    result[name] = self.get_timer_info(name)
                return result

