"""
State Machine DSL - Pythonic Domain-Specific Language for State Machines

This module provides a fluent Python API for defining state machines with
compiled expressions for better performance and type safety.
"""

from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
from .expression_compiler import compile_expression, SimpleExpressionCompiler


# Helper functions for expressions (will be injected into compiled expressions)
def is_sensor_event(instance: Any, sensor: str, value: int, topic: str) -> bool:
    """Check if instance is a sensor event with the specified value."""
    # This will be replaced by the actual implementation from StateMachineEngine
    pass


def get_sensor_value(instance: Any, sensor: str, topic: str) -> Optional[int]:
    """Get sensor value from instance."""
    pass


def matches_topic(instance: Any, pattern: str, topic: str) -> bool:
    """Check if topic matches pattern."""
    pass


def is_timer(instance: Any, *trigger_names: str) -> bool:
    """Check if instance is a timer trigger."""
    pass


@dataclass
class DSLState:
    """State definition in DSL."""
    name: str
    description: str = ""
    initial: bool = False


@dataclass
class DSLTransition:
    """Transition definition in DSL."""
    from_state: str
    to_state: str
    event_class: str
    condition: Union[str, Callable] = None  # String expression or compiled callable
    description: str = ""
    timer_name: str = ""
    actions: List[Dict[str, Any]] = field(default_factory=list)
    
    def __post_init__(self):
        """Compile condition if it's a string."""
        if isinstance(self.condition, str) and self.condition:
            # Compile will happen when we have helper functions
            self._condition_str = self.condition
            self._compiled_condition = None
        elif callable(self.condition):
            self._compiled_condition = self.condition
            self._condition_str = None
        else:
            self._condition_str = None
            self._compiled_condition = None
    
    def compile_condition(self, compiler: SimpleExpressionCompiler, context_vars: List[str]):
        """Compile the condition expression."""
        if self._condition_str:
            self._compiled_condition = compiler.compile(
                self._condition_str,
                context_vars
            )
    
    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate the condition."""
        if self._compiled_condition:
            return bool(self._compiled_condition(context))
        elif callable(self.condition):
            # Direct callable - extract needed params from context
            # This is a simplified version - in practice, we'd introspect the function
            return bool(self.condition(**context))
        else:
            return True  # No condition = always match


@dataclass
class DSLTimer:
    """Timer definition in DSL."""
    name: str
    state: str
    duration_seconds: float
    trigger_transition: str
    description: str = ""
    check_condition: Union[str, Callable] = None
    reset_condition: Union[str, Callable] = None
    event_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DSLEventHandler:
    """Event handler definition in DSL."""
    event_class: str
    condition: Union[str, Callable] = None
    description: str = ""
    actions: List[Dict[str, Any]] = field(default_factory=list)


class StateMachineDSL:
    """Builder for state machines using DSL."""
    
    def __init__(self, 
                 name: str,
                 main_topic: str,
                 helper_functions: Optional[Dict[str, Callable]] = None,
                 context_variables: Optional[Dict[str, Any]] = None):
        """Initialize the DSL builder.
        
        Args:
            name: State machine name
            main_topic: Main MQTT topic
            helper_functions: Dictionary of helper functions for expressions
            context_variables: Dictionary of context variables (e.g., thresholds, initial flags)
        """
        self.name = name
        self.main_topic = main_topic
        self.helper_functions = helper_functions or {}
        self.context_variables = context_variables or {}
        self.states: List[DSLState] = []
        self.transitions: List[DSLTransition] = []
        self.timers: List[DSLTimer] = []
        self.event_handlers: List[DSLEventHandler] = []
        self._compiler = SimpleExpressionCompiler(self.helper_functions)
    
    def add_state(self, 
                  name: str, 
                  description: str = "", 
                  initial: bool = False) -> 'StateMachineDSL':
        """Add a state to the state machine."""
        self.states.append(DSLState(name, description, initial))
        return self
    
    def add_transition(self,
                      from_state: str,
                      to_state: str,
                      event_class: str = "*Event",
                      condition: Union[str, Callable] = None,
                      description: str = "",
                      timer_name: str = "",
                      actions: List[Dict[str, Any]] = None) -> 'StateMachineDSL':
        """Add a transition to the state machine."""
        transition = DSLTransition(
            from_state=from_state,
            to_state=to_state,
            event_class=event_class,
            condition=condition,
            description=description,
            timer_name=timer_name,
            actions=actions or []
        )
        # Compile condition if it's a string
        if isinstance(condition, str) and condition:
            context_vars = ['event', 'topic', 'instance', 'state']
            transition.compile_condition(self._compiler, context_vars)
        self.transitions.append(transition)
        return self
    
    def add_timer(self,
                  name: str,
                  state: str,
                  duration_seconds: float,
                  trigger_transition: str,
                  description: str = "",
                  check_condition: Union[str, Callable] = None,
                  reset_condition: Union[str, Callable] = None,
                  event_data: Dict[str, Any] = None) -> 'StateMachineDSL':
        """Add a timer to the state machine."""
        self.timers.append(DSLTimer(
            name=name,
            state=state,
            duration_seconds=duration_seconds,
            trigger_transition=trigger_transition,
            description=description,
            check_condition=check_condition,
            reset_condition=reset_condition,
            event_data=event_data or {}
        ))
        return self
    
    def add_event_handler(self,
                         event_class: str,
                         condition: Union[str, Callable] = None,
                         description: str = "",
                         actions: List[Dict[str, Any]] = None) -> 'StateMachineDSL':
        """Add an event handler to the state machine."""
        handler = DSLEventHandler(
            event_class=event_class,
            condition=condition,
            description=description,
            actions=actions or []
        )
        self.event_handlers.append(handler)
        return self
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert DSL definition to dictionary format (for backward compatibility)."""
        result = {
            "name": self.name,
            "main_topic": self.main_topic,
            "context_variables": self.context_variables.copy(),
            "states": [
                {
                    "name": s.name,
                    "description": s.description,
                    "initial": s.initial
                }
                for s in self.states
            ],
            "transitions": [
                {
                    "from_state": t.from_state,
                    "to_state": t.to_state,
                    "event_class": t.event_class,
                    "condition": t._condition_str or (None if callable(t.condition) else ""),
                    "description": t.description,
                    "timer_name": t.timer_name,
                    "actions": t.actions
                }
                for t in self.transitions
            ],
            "timers": [
                {
                    "name": t.name,
                    "state": t.state,
                    "duration_seconds": t.duration_seconds,
                    "trigger_transition": t.trigger_transition,
                    "description": t.description,
                    "check_condition": t.check_condition if isinstance(t.check_condition, str) else None,
                    "reset_condition": t.reset_condition if isinstance(t.reset_condition, str) else None,
                    "event_data": t.event_data
                }
                for t in self.timers
            ],
            "event_handlers": [
                {
                    "event_class": h.event_class,
                    "condition": h.condition if isinstance(h.condition, str) else None,
                    "description": h.description,
                    "actions": h.actions
                }
                for h in self.event_handlers
            ]
        }
        return result
    
    def get_compiled_transitions(self) -> List[DSLTransition]:
        """Get transitions with compiled conditions."""
        return self.transitions


# Convenience function for creating state machines
def create_state_machine(name: str,
                        main_topic: str,
                        helper_functions: Optional[Dict[str, Callable]] = None,
                        context_variables: Optional[Dict[str, Any]] = None) -> StateMachineDSL:
    """Create a new state machine using DSL.
    
    Example:
        >>> sm = create_state_machine("bedroom_monitor", "home/esp04",
        ...                          context_variables={"min_healthy_memory_bytes": 2000})
        >>> sm.add_state("EMPTY", initial=True)
        >>> sm.add_state("OCCUPIED")
        >>> sm.add_transition("EMPTY", "OCCUPIED", 
        ...                   condition="is_sensor_event('body', 1)")
    """
    return StateMachineDSL(name, main_topic, helper_functions, context_variables)

