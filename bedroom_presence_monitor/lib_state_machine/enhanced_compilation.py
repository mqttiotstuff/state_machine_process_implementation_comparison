"""
Enhanced Compilation System for State Machines

This module provides comprehensive compilation of all expressions in a state machine:
- Transition conditions (already done)
- Action conditions
- Action value expressions
- Event handler conditions
- Timer check/reset conditions
- State evaluation expressions
"""

from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from .expression_compiler import SimpleExpressionCompiler
from .state_machine import (
    StateMachine, Transition, State, Timer, EventHandler, 
    TransitionAction
)


@dataclass
class CompiledAction:
    """Action with compiled condition and value expressions."""
    type: str
    condition: Optional[str] = None
    params: Dict[str, Any] = field(default_factory=dict)
    
    # Compiled versions
    compiled_condition: Optional[Callable] = None
    compiled_value_expressions: Dict[str, Callable] = field(default_factory=dict)
    
    def should_execute(self, context: Dict[str, Any]) -> bool:
        """Check if action should execute based on compiled condition."""
        if not self.condition:
            return True
        if self.compiled_condition:
            try:
                return bool(self.compiled_condition(context))
            except Exception as e:
                print(f"Warning: Compiled action condition failed: {e}", flush=True)
                return False
        return True
    
    def evaluate_value(self, key: str, context: Dict[str, Any]) -> Any:
        """Evaluate a value expression for this action."""
        if key in self.compiled_value_expressions:
            try:
                return self.compiled_value_expressions[key](context)
            except Exception as e:
                print(f"Warning: Compiled value expression failed for '{key}': {e}", flush=True)
                return self.params.get(key)
        return self.params.get(key)


@dataclass
class CompiledEventHandler:
    """Event handler with compiled condition."""
    event_class: str
    condition: Optional[str] = None
    actions: List[CompiledAction] = field(default_factory=list)
    description: str = ""
    
    compiled_condition: Optional[Callable] = None
    
    def should_execute(self, context: Dict[str, Any]) -> bool:
        """Check if handler should execute."""
        if not self.condition:
            return True
        if self.compiled_condition:
            try:
                return bool(self.compiled_condition(context))
            except Exception as e:
                print(f"Warning: Compiled handler condition failed: {e}", flush=True)
                return False
        return True


@dataclass
class CompiledTimer:
    """Timer with compiled conditions."""
    name: str
    state: str
    duration_seconds: float
    trigger_transition: str
    description: str = ""
    check_condition: Optional[str] = None
    reset_condition: Optional[str] = None
    event_data: Dict[str, Any] = field(default_factory=dict)
    
    compiled_check_condition: Optional[Callable] = None
    compiled_reset_condition: Optional[Callable] = None


@dataclass
class CompiledState:
    """State with compiled evaluation expression."""
    name: str
    description: str = ""
    expression: str = ""
    initial: bool = False
    
    compiled_expression: Optional[Callable] = None
    
    def evaluate(self, state_instance: Any, context: Dict[str, Any]) -> bool:
        """Evaluate if state instance matches this state."""
        if not self.expression:
            return True
        if self.compiled_expression:
            try:
                eval_context = {
                    'state': state_instance,
                    **context
                }
                return bool(self.compiled_expression(eval_context))
            except Exception as e:
                print(f"Warning: Compiled state expression failed: {e}", flush=True)
                return False
        return True


def compile_all_expressions(
    state_machine: StateMachine,
    helper_functions: Dict[str, Callable]
) -> StateMachine:
    """Compile all expressions in a state machine for maximum performance.
    
    This compiles:
    - Transition conditions (already done by compile_state_machine)
    - Action conditions
    - Action value expressions
    - Event handler conditions
    - Timer check/reset conditions
    - State evaluation expressions
    """
    compiler = SimpleExpressionCompiler(helper_functions)
    
    # Context variables for different expression types
    transition_context = ['event', 'topic', 'instance', 'state']
    action_context = ['topic', 'instance', 'transition', 'state', 
                     'last_body_detection_time', 'pending_empty_transition',
                     'datetime', 'now']
    handler_context = ['topic', 'instance', 'event', 'state',
                      'last_body_detection_time', 'pending_empty_transition']
    timer_context = ['state', 'timer_data', 'datetime', 'now']
    state_context = ['state']
    
    # Compile transition actions
    for transition in state_machine.transitions:
        if transition.actions:
            compiled_actions = []
            for action in transition.actions:
                compiled_action = CompiledAction(
                    type=action.type,
                    condition=action.condition,
                    params=action.params.copy()
                )
                
                # Compile action condition
                if action.condition:
                    try:
                        compiled_action.compiled_condition = compiler.compile(
                            action.condition,
                            action_context
                        )
                    except Exception as e:
                        print(f"Warning: Could not compile action condition '{action.condition}': {e}", flush=True)
                
                # Compile value expressions in params
                for key, value in action.params.items():
                    if isinstance(value, str) and any(op in value for op in ['datetime', 'now', 'if', 'else', '==', '!=']):
                        # Looks like an expression, try to compile it
                        try:
                            compiled_action.compiled_value_expressions[key] = compiler.compile(
                                value,
                                action_context
                            )
                        except Exception:
                            # Not a valid expression, keep as string
                            pass
                
                compiled_actions.append(compiled_action)
            
            # Replace actions with compiled versions
            transition.actions = compiled_actions
    
    # Compile event handlers
    compiled_handlers = []
    for handler in state_machine.event_handlers:
        compiled_handler = CompiledEventHandler(
            event_class=handler.event_class,
            condition=handler.condition,
            description=handler.description
        )
        
        # Compile handler condition
        if handler.condition:
            try:
                compiled_handler.compiled_condition = compiler.compile(
                    handler.condition,
                    handler_context
                )
            except Exception as e:
                print(f"Warning: Could not compile handler condition '{handler.condition}': {e}", flush=True)
        
        # Compile handler actions
        compiled_actions = []
        for action in handler.actions:
            compiled_action = CompiledAction(
                type=action.type,
                condition=action.condition,
                params=action.params.copy()
            )
            
            # Compile action condition
            if action.condition:
                try:
                    compiled_action.compiled_condition = compiler.compile(
                        action.condition,
                        action_context
                    )
                except Exception as e:
                    print(f"Warning: Could not compile action condition: {e}", flush=True)
            
            # Compile value expressions
            for key, value in action.params.items():
                if isinstance(value, str) and any(op in value for op in ['datetime', 'now', 'if', 'else']):
                    try:
                        compiled_action.compiled_value_expressions[key] = compiler.compile(
                            value,
                            action_context
                        )
                    except Exception:
                        pass
            
            compiled_actions.append(compiled_action)
        
        compiled_handler.actions = compiled_actions
        compiled_handlers.append(compiled_handler)
    
    # Replace event handlers
    state_machine.event_handlers = compiled_handlers
    
    # Compile timers
    compiled_timers = []
    for timer in state_machine.timers:
        compiled_timer = CompiledTimer(
            name=timer.name,
            state=timer.state,
            duration_seconds=timer.duration_seconds,
            trigger_transition=timer.trigger_transition,
            description=timer.description,
            check_condition=timer.check_condition,
            reset_condition=timer.reset_condition,
            event_data=timer.event_data.copy()
        )
        
        # Compile check condition
        if timer.check_condition:
            try:
                compiled_timer.compiled_check_condition = compiler.compile(
                    timer.check_condition,
                    timer_context
                )
            except Exception as e:
                print(f"Warning: Could not compile timer check condition: {e}", flush=True)
        
        # Compile reset condition
        if timer.reset_condition:
            try:
                compiled_timer.compiled_reset_condition = compiler.compile(
                    timer.reset_condition,
                    timer_context
                )
            except Exception as e:
                print(f"Warning: Could not compile timer reset condition: {e}", flush=True)
        
        compiled_timers.append(compiled_timer)
    
    # Replace timers
    state_machine.timers = compiled_timers
    
    # Compile states
    compiled_states = []
    for state in state_machine.states:
        compiled_state = CompiledState(
            name=state.name,
            description=state.description,
            expression=state.expression,
            initial=state.initial
        )
        
        # Compile state expression
        if state.expression:
            try:
                compiled_state.compiled_expression = compiler.compile(
                    state.expression,
                    state_context
                )
            except Exception as e:
                print(f"Warning: Could not compile state expression: {e}", flush=True)
        
        compiled_states.append(compiled_state)
    
    # Replace states
    state_machine.states = compiled_states
    
    return state_machine

