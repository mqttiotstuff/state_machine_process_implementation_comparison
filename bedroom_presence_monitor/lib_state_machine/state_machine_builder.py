"""
State machine builder for creating state machines from definitions.
"""

from typing import Dict, Any, List
from .state_machine import StateMachine, State, Transition, TransitionAction, Action, EventHandler, Timer


def build_state_machine(
    name: str,
    main_topic: str,
    state_definitions: List[Dict[str, Any]],
    transition_definitions: List[Dict[str, Any]],
    timer_definitions: List[Dict[str, Any]] = None,
    event_handler_definitions: List[Dict[str, Any]] = None,
    context_variables: Dict[str, Any] = None
) -> StateMachine:
    """Build a state machine from definitions."""
    states = []
    for state_def in state_definitions:
        state = State(
            name=state_def["name"],
            description=state_def.get("description", ""),
            expression=state_def.get("expression", state_def.get("evaluation_expression", "")),
            initial=state_def.get("initial", False)
        )
        states.append(state)
    
    transitions = []
    for trans_def in transition_definitions:
        # Parse transition actions
        actions = []
        for action_def in trans_def.get("actions", []):
            action = TransitionAction(
                type=action_def["type"],
                condition=action_def.get("condition", ""),
                params=action_def.get("params", {})
            )
            actions.append(action)
        
        transition = Transition(
            from_state=trans_def["from_state"],
            to_state=trans_def["to_state"],
            event_class=trans_def.get("event_class", trans_def.get("event_class_name", "")),
            condition=trans_def.get("condition", trans_def.get("condition_expression", "")),
            description=trans_def.get("description", ""),
            timer_name=trans_def.get("timer_name", ""),
            actions=actions
        )
        transitions.append(transition)
    
    timers = []
    if timer_definitions:
        for timer_def in timer_definitions:
            timer = Timer(
                name=timer_def["name"],
                state=timer_def["state"],
                duration_seconds=timer_def.get("duration_seconds", timer_def.get("duration", 0)),
                trigger_transition=timer_def.get("trigger_transition", timer_def.get("trigger", "")),
                reset_condition=timer_def.get("reset_condition", ""),
                check_condition=timer_def.get("check_condition", ""),
                description=timer_def.get("description", ""),
                event_data=timer_def.get("event_data", {})
            )
            timers.append(timer)
    
    event_handlers = []
    if event_handler_definitions:
        for handler_def in event_handler_definitions:
            # Parse handler actions
            actions = []
            for action_def in handler_def.get("actions", []):
                action = Action(
                    type=action_def["type"],
                    condition=action_def.get("condition", ""),
                    params=action_def.get("params", {})
                )
                actions.append(action)
            
            handler = EventHandler(
                event_class=handler_def.get("event_class", "*Event"),
                condition=handler_def.get("condition", ""),
                actions=actions,
                description=handler_def.get("description", "")
            )
            event_handlers.append(handler)
    
    return StateMachine(
        name=name,
        main_topic=main_topic,
        states=states,
        transitions=transitions,
        timers=timers,
        event_handlers=event_handlers,
        context_variables=context_variables or {}
    )


def create_state_machine_from_dict(config: Dict[str, Any]) -> StateMachine:
    """Create a state machine from a dictionary configuration."""
    sm = build_state_machine(
        name=config["name"],
        main_topic=config["main_topic"],
        state_definitions=config["states"],
        transition_definitions=config["transitions"],
        timer_definitions=config.get("timers", []),
        event_handler_definitions=config.get("event_handlers", [])
    )
    # Set context variables if provided
    if "context_variables" in config:
        sm.context_variables = config["context_variables"]
    return sm
