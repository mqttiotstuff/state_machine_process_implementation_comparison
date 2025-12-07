use crate::lib_state_machine::helpers::EvaluationContext;
use crate::lib_state_machine::state_machine::{State, Transition, Timer, EventHandler};
use serde_json::Value;
use std::collections::HashMap;
use thiserror::Error;

#[derive(Error, Debug)]
pub enum StateMachineError {
    #[error("Invalid state: {0}")]
    InvalidState(String),
    #[error("Invalid transition: {0}")]
    InvalidTransition(String),
    #[error("State machine error: {0}")]
    Other(String),
}

#[derive(Error, Debug)]
#[error("Invalid state: {0}")]
pub struct InvalidStateError(pub String);

#[derive(Error, Debug)]
#[error("Invalid transition: {0}")]
pub struct InvalidTransitionError(pub String);

/// State machine engine for tracking device states and transitions
pub struct StateMachine {
    pub name: String,
    pub main_topic: String,
    pub states: Vec<State>,
    pub transitions: Vec<Transition>,
    pub timers: Vec<Timer>,
    pub event_handlers: Vec<EventHandler>,
    pub context_variables: HashMap<String, Value>,
    pub current_state: Option<String>,
    pub state_history: Vec<Value>,
    max_state_history: usize,
}

impl StateMachine {
    pub fn new(name: String, main_topic: String) -> Self {
        Self {
            name,
            main_topic,
            states: Vec::new(),
            transitions: Vec::new(),
            timers: Vec::new(),
            event_handlers: Vec::new(),
            context_variables: HashMap::new(),
            current_state: None,
            state_history: Vec::new(),
            max_state_history: 50, // Bounded history
        }
    }

    pub fn add_state(&mut self, state: State) {
        self.states.push(state);
    }

    pub fn add_transition(&mut self, transition: Transition) {
        self.transitions.push(transition);
    }

    pub fn add_timer(&mut self, timer: Timer) {
        self.timers.push(timer);
    }

    pub fn add_event_handler(&mut self, handler: EventHandler) {
        self.event_handlers.push(handler);
    }

    pub fn set_context_variable(&mut self, key: String, value: Value) {
        self.context_variables.insert(key, value);
    }

    pub fn get_context_variable(&self, key: &str) -> Option<&Value> {
        self.context_variables.get(key)
    }

    pub fn update_context_variable(&mut self, key: String, value: Value) {
        self.context_variables.insert(key, value);
    }

    pub fn validate(&mut self) -> Result<(), StateMachineError> {
        if self.states.is_empty() {
            return Err(StateMachineError::InvalidState(
                "State machine must have at least one state".to_string(),
            ));
        }

        let initial_states: Vec<_> = self.states.iter().filter(|s| s.initial).collect();
        if initial_states.is_empty() {
            return Err(StateMachineError::InvalidState(
                "State machine must have at least one initial state".to_string(),
            ));
        }
        if initial_states.len() > 1 {
            return Err(StateMachineError::InvalidState(
                "State machine can only have one initial state".to_string(),
            ));
        }

        self.current_state = Some(initial_states[0].name.clone());

        let state_names: std::collections::HashSet<_> = self.states.iter().map(|s| &s.name).collect();

        for transition in &self.transitions {
            if !state_names.contains(&transition.from_state) {
                return Err(StateMachineError::InvalidTransition(format!(
                    "Transition from_state '{}' does not exist",
                    transition.from_state
                )));
            }
            if !state_names.contains(&transition.to_state) {
                return Err(StateMachineError::InvalidTransition(format!(
                    "Transition to_state '{}' does not exist",
                    transition.to_state
                )));
            }
        }

        Ok(())
    }

    pub fn process_event(
        &mut self,
        event_instance: Value,
        event_class_name: &str,
        topic: &str,
    ) -> Result<Option<Value>, StateMachineError> {
        let current_state = self.current_state.as_ref().ok_or_else(|| {
            StateMachineError::InvalidState("State machine has no current state".to_string())
        })?;

        // Create evaluation context
        let context = EvaluationContext::new(event_instance.clone(), topic.to_string())
            .with_state(current_state.clone())
            .with_context_vars(self.context_variables.clone());

        // Find matching transitions
        let matching_transitions: Vec<_> = self
            .transitions
            .iter()
            .filter(|t| t.from_state == *current_state)
            .filter(|t| t.matches_event(event_class_name, &context))
            .collect();

        if matching_transitions.is_empty() {
            return Ok(None);
        }

        if matching_transitions.len() > 1 {
            return Err(StateMachineError::InvalidTransition(format!(
                "Multiple transitions match event {} from state {}",
                event_class_name, current_state
            )));
        }

        let transition = matching_transitions[0].clone();
        let old_state = current_state.clone();
        self.current_state = Some(transition.to_state.clone());

        // Execute transition actions
        // TODO: Implement action execution

        // Create transition info
        let transition_info = serde_json::json!({
            "old_state": old_state,
            "new_state": transition.to_state,
            "event": event_class_name,
            "timestamp": chrono::Utc::now().to_rfc3339(),
            "trigger": "event"
        });

        // Add to history (bounded)
        self.state_history.push(transition_info.clone());
        if self.state_history.len() > self.max_state_history {
            self.state_history.remove(0);
        }

        Ok(Some(transition_info))
    }

    pub fn get_current_state(&self) -> Option<&String> {
        self.current_state.as_ref()
    }

    pub fn get_timers(&self) -> &[Timer] {
        &self.timers
    }

    pub fn get_event_handlers(&self) -> &[EventHandler] {
        &self.event_handlers
    }
}
