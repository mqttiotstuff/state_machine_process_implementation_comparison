"""
Action Context Class for Type-Safe Action Validation

This module provides a context class that validates actions at compile time,
ensuring type safety and catching errors early.
"""

from typing import Dict, Any, List, Optional, Union, Callable
from dataclasses import dataclass, field
from enum import Enum


class ActionType(Enum):
    """Valid action types."""
    SET_FLAG = "set_flag"
    UPDATE_CONTEXT = "update_context"
    CANCEL_TIMER = "cancel_timer"
    RESET_TIMER = "reset_timer"
    TRIGGER_TRANSITION = "trigger_transition"
    START_TIMER = "start_timer"
    STOP_TIMER = "stop_timer"


@dataclass
class ActionParameter:
    """Definition of an action parameter with validation."""
    name: str
    type: type
    required: bool = True
    description: str = ""
    validator: Optional[Callable] = None  # Custom validation function


@dataclass
class ActionDefinition:
    """Definition of a valid action type."""
    action_type: ActionType
    description: str
    parameters: List[ActionParameter] = field(default_factory=list)
    allowed_conditions: Optional[List[str]] = None  # Valid condition patterns
    
    def validate_params(self, params: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate action parameters.
        
        Returns:
            (is_valid, error_message)
        """
        # Check required parameters
        for param in self.parameters:
            if param.required and param.name not in params:
                return False, f"Missing required parameter '{param.name}' for action '{self.action_type.value}'"
            
            if param.name in params:
                value = params[param.name]
                # Type check
                if not isinstance(value, param.type) and not (param.type == str and isinstance(value, str)):
                    return False, f"Parameter '{param.name}' must be of type {param.type.__name__}, got {type(value).__name__}"
                
                # Custom validator
                if param.validator:
                    try:
                        if not param.validator(value):
                            return False, f"Parameter '{param.name}' failed validation"
                    except Exception as e:
                        return False, f"Parameter '{param.name}' validation error: {e}"
        
        # Check for unknown parameters
        known_params = {p.name for p in self.parameters}
        unknown_params = set(params.keys()) - known_params
        if unknown_params:
            return False, f"Unknown parameters: {', '.join(unknown_params)}"
        
        return True, None


class ActionContext:
    """Context class for validating and managing actions."""
    
    # Define valid action types and their parameters
    ACTION_DEFINITIONS: Dict[ActionType, ActionDefinition] = {
        ActionType.SET_FLAG: ActionDefinition(
            action_type=ActionType.SET_FLAG,
            description="Set a flag value",
            parameters=[
                ActionParameter("pending_empty_transition", bool, required=False),
            ]
        ),
        ActionType.UPDATE_CONTEXT: ActionDefinition(
            action_type=ActionType.UPDATE_CONTEXT,
            description="Update context variables",
            parameters=[
                ActionParameter("last_body_detection_time", Union[type(None), str], required=False),
            ]
        ),
        ActionType.CANCEL_TIMER: ActionDefinition(
            action_type=ActionType.CANCEL_TIMER,
            description="Cancel one or more timers",
            parameters=[
                ActionParameter("timers", list, required=True, 
                              validator=lambda v: isinstance(v, list) and all(isinstance(t, str) for t in v)),
            ]
        ),
        ActionType.RESET_TIMER: ActionDefinition(
            action_type=ActionType.RESET_TIMER,
            description="Reset one or more timers",
            parameters=[
                ActionParameter("timers", list, required=True,
                              validator=lambda v: isinstance(v, list) and all(isinstance(t, str) for t in v)),
            ]
        ),
        ActionType.TRIGGER_TRANSITION: ActionDefinition(
            action_type=ActionType.TRIGGER_TRANSITION,
            description="Manually trigger a transition",
            parameters=[
                ActionParameter("event", dict, required=True),
                ActionParameter("event_class", str, required=True),
                ActionParameter("callback", str, required=False),
            ]
        ),
    }
    
    @classmethod
    def validate_action(cls, action_type: str, params: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate an action.
        
        Args:
            action_type: Type of action (string)
            params: Action parameters
            
        Returns:
            (is_valid, error_message)
        """
        try:
            action_enum = ActionType(action_type)
        except ValueError:
            return False, f"Unknown action type: {action_type}"
        
        if action_enum not in cls.ACTION_DEFINITIONS:
            return False, f"Action type '{action_type}' not defined"
        
        definition = cls.ACTION_DEFINITIONS[action_enum]
        return definition.validate_params(params)
    
    @classmethod
    def validate_actions(cls, actions: List[Dict[str, Any]]) -> List[tuple[bool, Optional[str]]]:
        """Validate a list of actions.
        
        Returns:
            List of (is_valid, error_message) tuples
        """
        results = []
        for action in actions:
            action_type = action.get('type')
            params = action.get('params', {})
            is_valid, error = cls.validate_action(action_type, params)
            results.append((is_valid, error))
        return results
    
    @classmethod
    def get_action_info(cls, action_type: str) -> Optional[ActionDefinition]:
        """Get information about an action type."""
        try:
            action_enum = ActionType(action_type)
            return cls.ACTION_DEFINITIONS.get(action_enum)
        except ValueError:
            return None
    
    @classmethod
    def list_action_types(cls) -> List[str]:
        """List all valid action types."""
        return [action_type.value for action_type in ActionType]


def validate_state_machine_actions(state_machine_config: Dict[str, Any]) -> Dict[str, Any]:
    """Validate all actions in a state machine configuration.
    
    Returns:
        Dictionary with validation results:
        {
            'valid': bool,
            'errors': List[str],
            'warnings': List[str]
        }
    """
    errors = []
    warnings = []
    
    # Validate transition actions
    for transition in state_machine_config.get('transitions', []):
        actions = transition.get('actions', [])
        for i, action in enumerate(actions):
            action_type = action.get('type')
            params = action.get('params', {})
            is_valid, error = ActionContext.validate_action(action_type, params)
            if not is_valid:
                errors.append(
                    f"Transition {transition.get('from_state')} -> {transition.get('to_state')}, "
                    f"action {i}: {error}"
                )
    
    # Validate event handler actions
    for handler in state_machine_config.get('event_handlers', []):
        actions = handler.get('actions', [])
        for i, action in enumerate(actions):
            action_type = action.get('type')
            params = action.get('params', {})
            is_valid, error = ActionContext.validate_action(action_type, params)
            if not is_valid:
                errors.append(
                    f"Event handler '{handler.get('event_class')}', "
                    f"action {i}: {error}"
                )
    
    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings
    }

