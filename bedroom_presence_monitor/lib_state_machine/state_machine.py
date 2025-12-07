"""
State machine modeling engine for MQTT topic-based state machines.

This module provides:
- StateMachine: Core state machine engine
- State: State definition with evaluation expressions
- Transition: Transition definition with event classes and conditions
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field


class StateMachineError(Exception):
    """Base exception for state machine errors."""
    pass


class InvalidStateError(StateMachineError):
    """Raised when an invalid state is encountered."""
    pass


class InvalidTransitionError(StateMachineError):
    """Raised when an invalid transition is attempted."""
    pass


@dataclass
class State:
    """Represents a state in the state machine."""
    name: str
    description: str = ""
    expression: str = ""  # Python expression to evaluate against state dataclass
    initial: bool = False  # Whether this is an initial state
    
    def evaluate(self, state_instance: Any) -> bool:
        """Evaluate if the state instance matches this state."""
        if not self.expression:
            return True
        
        try:
            context = {
                'state': state_instance,
                'hasattr': hasattr,
                'getattr': getattr,
                'isinstance': isinstance,
                'len': len,
                'bool': bool,
                'int': int,
                'float': float,
                'str': str,
            }
            result = eval(self.expression, {"__builtins__": {}}, context)
            return bool(result)
        except Exception as e:
            raise StateMachineError(f"Error evaluating state expression '{self.expression}': {e}")


@dataclass
class Timer:
    """Represents a timer configuration for a state machine."""
    name: str  # Unique timer identifier
    state: str  # State this timer applies to
    duration_seconds: float  # Timer duration in seconds
    trigger_transition: str  # Transition name or event to trigger when timer expires
    reset_condition: str = ""  # Optional Python expression - if True, timer resets
    check_condition: str = ""  # Optional Python expression - if False, timer doesn't start/check
    description: str = ""
    event_data: Dict[str, Any] = field(default_factory=dict)  # Data to include in triggered event


@dataclass
class Action:
    """Represents an action to execute."""
    type: str  # "update_context", "cancel_timer", "reset_timer", "set_flag", "trigger_transition"
    condition: str = ""  # Optional Python expression - action only executes if True
    params: Dict[str, Any] = field(default_factory=dict)  # Action-specific parameters


@dataclass
class TransitionAction(Action):
    """Represents an action to execute when a transition occurs."""
    pass


@dataclass
class EventHandler:
    """Represents an event handler that executes actions when events match."""
    event_class: str  # Event class to match (supports wildcards)
    condition: str = ""  # Optional Python expression to match events
    actions: List[Action] = field(default_factory=list)  # Actions to execute
    description: str = ""


@dataclass
class Transition:
    """Represents a transition in the state machine."""
    from_state: str
    to_state: str
    event_class: str  # Name of the event dataclass
    condition: str = ""  # Optional Python expression to evaluate against event
    description: str = ""
    timer_name: str = ""  # Optional: name of timer that can trigger this transition
    actions: List[TransitionAction] = field(default_factory=list)  # Actions to execute on transition
    
    def matches_event(self, event_instance: Any, event_class_name: str, evaluation_context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if an event matches this transition."""
        # Check if event class matches (support wildcard patterns)
        if self.event_class.startswith("*"):
            pattern = self.event_class[1:]
            if not event_class_name.endswith(pattern):
                return False
        elif self.event_class.endswith("*"):
            pattern = self.event_class[:-1]
            if not event_class_name.startswith(pattern):
                return False
        else:
            if event_class_name != self.event_class:
                return False
        
        if not self.condition:
            return True
        
        try:
            context = {
                'event': event_instance,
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
            # Merge in any additional context provided (e.g., helper functions from engine)
            if evaluation_context:
                context.update(evaluation_context)
            result = eval(self.condition, {"__builtins__": {}}, context)
            return bool(result)
        except Exception as e:
            raise StateMachineError(f"Error evaluating transition condition '{self.condition}': {e}")


@dataclass
class StateMachine:
    """State machine engine for tracking device states and transitions."""
    
    name: str
    main_topic: str
    states: List[State] = field(default_factory=list)
    transitions: List[Transition] = field(default_factory=list)
    timers: List[Timer] = field(default_factory=list)  # Timer configurations
    event_handlers: List[EventHandler] = field(default_factory=list)  # Event handlers
    context_variables: Dict[str, Any] = field(default_factory=dict)  # Generic context variables (e.g., thresholds, flags)
    current_state: Optional[str] = None
    state_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate the state machine definition."""
        if not self.states:
            raise InvalidStateError("State machine must have at least one state")
        
        initial_states = [s for s in self.states if s.initial]
        if not initial_states:
            raise InvalidStateError("State machine must have at least one initial state")
        if len(initial_states) > 1:
            raise InvalidStateError("State machine can only have one initial state")
        
        self.current_state = initial_states[0].name
        
        state_names = {s.name for s in self.states}
        for transition in self.transitions:
            if transition.from_state not in state_names:
                raise InvalidTransitionError(f"Transition from_state '{transition.from_state}' does not exist")
            if transition.to_state not in state_names:
                raise InvalidTransitionError(f"Transition to_state '{transition.to_state}' does not exist")
        
        # Validate timers
        timer_names = {t.name for t in self.timers}
        for timer in self.timers:
            if timer.state not in state_names:
                raise InvalidStateError(f"Timer '{timer.name}' references non-existent state '{timer.state}'")
        
        # Validate transitions reference valid timers (if timer_name is specified)
        for transition in self.transitions:
            if transition.timer_name and transition.timer_name not in timer_names:
                raise InvalidStateError(f"Transition from '{transition.from_state}' to '{transition.to_state}' references non-existent timer '{transition.timer_name}'")
    
    def evaluate_state(self, state_instance: Any) -> Optional[str]:
        """Evaluate the current state from a state dataclass instance."""
        for state in self.states:
            try:
                if state.evaluate(state_instance):
                    return state.name
            except StateMachineError:
                continue
        return None
    
    def update_state(self, state_instance: Any) -> Optional[Dict[str, Any]]:
        """Update the current state based on incoming state data."""
        new_state = self.evaluate_state(state_instance)
        if new_state is None:
            return None
        
        if new_state != self.current_state:
            old_state = self.current_state
            self.current_state = new_state
            change_info = {
                "old_state": old_state,
                "new_state": new_state,
                "timestamp": None,
                "trigger": "state_evaluation"
            }
            self.state_history.append(change_info)
            return change_info
        return None
    
    def process_event(self, event_instance: Any, event_class_name: str, evaluation_context: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Process an event and trigger transitions if applicable."""
        if self.current_state is None:
            raise InvalidStateError("State machine has no current state")
        
        matching_transitions = [
            t for t in self.transitions
            if t.from_state == self.current_state and t.matches_event(event_instance, event_class_name, evaluation_context)
        ]
        
        if not matching_transitions:
            return None
        
        if len(matching_transitions) > 1:
            raise InvalidTransitionError(f"Multiple transitions match event {event_class_name} from state {self.current_state}")
        
        transition = matching_transitions[0]
        old_state = self.current_state
        self.current_state = transition.to_state
        
        transition_info = {
            "old_state": old_state,
            "new_state": transition.to_state,
            "event": event_class_name,
            "timestamp": getattr(event_instance, 'timestamp', None),
            "trigger": "event"
        }
        self.state_history.append(transition_info)
        return transition_info
    
    def get_state_info(self) -> Dict[str, Any]:
        """Get current state machine information."""
        return {
            "name": self.name,
            "main_topic": self.main_topic,
            "current_state": self.current_state,
            "states": [{"name": s.name, "description": s.description} for s in self.states],
            "history_count": len(self.state_history)
        }
    
    def reset(self):
        """Reset the state machine to its initial state."""
        initial_states = [s for s in self.states if s.initial]
        if initial_states:
            self.current_state = initial_states[0].name
            self.state_history.clear()
