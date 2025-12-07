"""
Generic State Machine Library

This library provides a complete, generic state machine implementation that can be
used for any state machine-based system. It includes:

- Core state machine engine
- Timer management
- DSL for defining state machines
- Expression compilation
- Action system
- Event handling

All components are generic and business-logic-free, making them reusable across
different state machine applications.
"""

from .state_machine import (
    StateMachine,
    State,
    Transition,
    Timer,
    Action,
    TransitionAction,
    EventHandler,
    StateMachineError,
    InvalidStateError,
    InvalidTransitionError,
)

from .state_machine_engine import StateMachineEngine

from .timer_manager import TimerManager

from .state_machine_builder import (
    build_state_machine,
    create_state_machine_from_dict,
)

from .statemachine_dsl import (
    create_state_machine,
    StateMachineDSL,
)

from .expression_compiler import ExpressionCompiler

from .enhanced_compilation import (
    compile_all_expressions,
)
from .compiled_state_machine import (
    compile_state_machine,
)

from .action_context import ActionContext, validate_state_machine_actions

from .action_dsl import (
    Action,
    actions,
)

# CompiledStateMachine is not a class, just compile_state_machine function

__all__ = [
    # Core classes
    'StateMachine',
    'State',
    'Transition',
    'Timer',
    'Action',
    'TransitionAction',
    'EventHandler',
    'StateMachineEngine',
    'TimerManager',
    # Exceptions
    'StateMachineError',
    'InvalidStateError',
    'InvalidTransitionError',
    # Builders
    'build_state_machine',
    'create_state_machine_from_dict',
    # DSL
    'create_state_machine',
    'StateMachineDSL',
    # Compilation
    'ExpressionCompiler',
    'compile_state_machine',
    'compile_all_expressions',
    # Actions
    'ActionContext',
    'validate_state_machine_actions',
    'Action',
    'actions',
    # Compiled (compile_state_machine function)
]

