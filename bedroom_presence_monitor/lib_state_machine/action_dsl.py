"""
Action DSL - Pythonic Action Definitions

This module provides a fluent Python API for defining actions in state machines,
replacing dictionary-based definitions with type-safe, readable Python code.
"""

from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass


@dataclass
class ActionBuilder:
    """Builder for creating actions with fluent API."""
    action_type: str
    condition: Optional[str] = None
    params: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.params is None:
            self.params = {}
    
    def when(self, condition: str) -> 'ActionBuilder':
        """Add a condition to the action."""
        self.condition = condition
        return self
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format for backward compatibility."""
        result = {
            "type": self.action_type,
            "params": self.params.copy()
        }
        if self.condition:
            result["condition"] = self.condition
        return result


class Action:
    """Fluent API for creating actions."""
    
    @staticmethod
    def set_flag(pending_empty_transition: Optional[bool] = None, **kwargs) -> ActionBuilder:
        """Set a flag value.
        
        Args:
            pending_empty_transition: Value for pending_empty_transition flag
            **kwargs: Additional flag values
        """
        params = {}
        if pending_empty_transition is not None:
            params["pending_empty_transition"] = pending_empty_transition
        params.update(kwargs)
        return ActionBuilder("set_flag", params=params)
    
    @staticmethod
    def update_context(
        last_body_detection_time: Optional[Union[str, None]] = None,
        **kwargs
    ) -> ActionBuilder:
        """Update context variables.
        
        Args:
            last_body_detection_time: Value or expression for last_body_detection_time
            **kwargs: Additional context variables
        """
        params = {}
        if last_body_detection_time is not None:
            params["last_body_detection_time"] = last_body_detection_time
        params.update(kwargs)
        return ActionBuilder("update_context", params=params)
    
    @staticmethod
    def cancel_timer(timers: Union[str, List[str]]) -> ActionBuilder:
        """Cancel one or more timers.
        
        Args:
            timers: Timer name(s) to cancel
        """
        if isinstance(timers, str):
            timers = [timers]
        return ActionBuilder("cancel_timer", params={"timers": timers})
    
    @staticmethod
    def reset_timer(timers: Union[str, List[str]]) -> ActionBuilder:
        """Reset one or more timers.
        
        Args:
            timers: Timer name(s) to reset
        """
        if isinstance(timers, str):
            timers = [timers]
        return ActionBuilder("reset_timer", params={"timers": timers})
    
    @staticmethod
    def trigger_transition(
        event: Dict[str, Any],
        event_class: str = "*Event",
        callback: Optional[str] = None
    ) -> ActionBuilder:
        """Manually trigger a transition.
        
        Args:
            event: Event data dictionary
            event_class: Event class name
            callback: Optional callback name
        """
        params = {
            "event": event,
            "event_class": event_class
        }
        if callback:
            params["callback"] = callback
        return ActionBuilder("trigger_transition", params=params)
    
    @staticmethod
    def start_timer(timers: Union[str, List[str]]) -> ActionBuilder:
        """Start one or more timers.
        
        Args:
            timers: Timer name(s) to start
        """
        if isinstance(timers, str):
            timers = [timers]
        return ActionBuilder("start_timer", params={"timers": timers})
    
    @staticmethod
    def stop_timer(timers: Union[str, List[str]]) -> ActionBuilder:
        """Stop one or more timers.
        
        Args:
            timers: Timer name(s) to stop
        """
        if isinstance(timers, str):
            timers = [timers]
        return ActionBuilder("stop_timer", params={"timers": timers})


# Convenience function for creating action lists
def actions(*action_builders: ActionBuilder) -> List[Dict[str, Any]]:
    """Convert action builders to list of dictionaries.
    
    Usage:
        actions(
            Action.set_flag(pending_empty_transition=False).when("not matches_topic('health')"),
            Action.cancel_timer(["empty_delay"]).when("not matches_topic('health')")
        )
    """
    return [builder.to_dict() for builder in action_builders]

