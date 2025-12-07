use crate::lib_state_machine::actions::Action;

/// Represents an event handler in the state machine
#[derive(Debug, Clone)]
pub struct EventHandler {
    pub event_class: String,
    pub condition: Option<String>,
    pub description: Option<String>,
    pub actions: Vec<Action>,
}

impl EventHandler {
    pub fn new(event_class: String, condition: Option<String>) -> Self {
        Self {
            event_class,
            condition,
            description: None,
            actions: Vec::new(),
        }
    }

    pub fn with_actions(mut self, actions: Vec<Action>) -> Self {
        self.actions = actions;
        self
    }

    pub fn with_description(mut self, description: String) -> Self {
        self.description = Some(description);
        self
    }
}

