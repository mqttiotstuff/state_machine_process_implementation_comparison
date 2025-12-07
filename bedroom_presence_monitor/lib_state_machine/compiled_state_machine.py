"""
Enhanced State Machine with Compiled Expression Support

This module extends the base state machine to support compiled expressions
for better performance.
"""

from typing import Dict, Any, Optional, Callable
from .state_machine import StateMachine, Transition, State, Timer, EventHandler, TransitionAction
from .expression_compiler import SimpleExpressionCompiler, compile_expression


class CompiledTransition(Transition):
    """Transition with compiled condition support."""
    
    def __init__(self, *args, compiled_condition: Optional[Callable] = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.compiled_condition = compiled_condition
        self._use_compiled = compiled_condition is not None
    
    def matches_event(self, 
                     event_instance: Any, 
                     event_class_name: str, 
                     evaluation_context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if an event matches this transition (using compiled condition if available)."""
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
        
        if not self.condition and not self.compiled_condition:
            return True
        
        # Use compiled condition if available (much faster)
        if self._use_compiled and self.compiled_condition:
            try:
                context = {
                    'event': event_instance,
                    'topic': evaluation_context.get('topic', '') if evaluation_context else '',
                    'instance': event_instance,
                    'state': evaluation_context.get('state') if evaluation_context else None,
                    **(evaluation_context or {})
                }
                result = self.compiled_condition(context)
                return bool(result)
            except Exception as e:
                # Fallback to string evaluation if compiled fails
                print(f"Warning: Compiled condition failed, falling back to eval: {e}", flush=True)
                self._use_compiled = False
        
        # Fallback to original string-based evaluation
        return super().matches_event(event_instance, event_class_name, evaluation_context)


def compile_state_machine(state_machine: StateMachine,
                         helper_functions: Dict[str, Callable]) -> StateMachine:
    """Compile all expressions in a state machine for better performance.
    
    Args:
        state_machine: The state machine to compile
        helper_functions: Dictionary of helper functions available in expressions
        
    Returns:
        State machine with compiled transitions (mutates original)
    """
    compiler = SimpleExpressionCompiler(helper_functions)
    context_vars = ['event', 'topic', 'instance', 'state']
    
    # Compile transition conditions
    compiled_transitions = []
    for transition in state_machine.transitions:
        if transition.condition:
            try:
                compiled_condition = compiler.compile(
                    transition.condition,
                    context_vars
                )
                compiled_trans = CompiledTransition(
                    from_state=transition.from_state,
                    to_state=transition.to_state,
                    event_class=transition.event_class,
                    condition=transition.condition,  # Keep original for fallback
                    description=transition.description,
                    timer_name=transition.timer_name,
                    actions=transition.actions,
                    compiled_condition=compiled_condition
                )
                compiled_transitions.append(compiled_trans)
            except Exception as e:
                print(f"Warning: Could not compile transition condition '{transition.condition}': {e}", flush=True)
                # Keep original transition if compilation fails
                compiled_transitions.append(transition)
        else:
            compiled_transitions.append(transition)
    
    # Replace transitions with compiled versions
    state_machine.transitions = compiled_transitions
    
    return state_machine

