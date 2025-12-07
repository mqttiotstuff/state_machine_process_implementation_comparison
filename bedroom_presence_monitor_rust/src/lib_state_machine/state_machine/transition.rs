use crate::lib_state_machine::helpers::EvaluationContext;
use crate::lib_state_machine::actions::Action;

/// Represents a transition in the state machine
#[derive(Debug, Clone)]
pub struct Transition {
    pub from_state: String,
    pub to_state: String,
    pub event_class: String,
    pub condition: Option<String>,
    pub description: Option<String>,
    pub timer_name: Option<String>,
    pub actions: Vec<Action>,
}

impl Transition {
    pub fn new(
        from_state: String,
        to_state: String,
        event_class: String,
        condition: Option<String>,
    ) -> Self {
        Self {
            from_state,
            to_state,
            event_class,
            condition,
            description: None,
            timer_name: None,
            actions: Vec::new(),
        }
    }

    /// Check if an event matches this transition
    pub fn matches_event(
        &self,
        event_class_name: &str,
        context: &EvaluationContext,
    ) -> bool {
        // Check event class match (support wildcard patterns)
        let event_class_matches = self.matches_event_class(event_class_name);
        if !event_class_matches {
            return false;
        }

        // If no condition, always match
        if let Some(ref condition) = self.condition {
            let result = crate::lib_state_machine::helpers::evaluate_condition(condition, context);
            if !result {
                tracing::debug!("Transition {} -> {} condition failed: {}", 
                    self.from_state, self.to_state, condition);
            }
            result
        } else {
            true
        }
    }

    fn matches_event_class(&self, event_class_name: &str) -> bool {
        if self.event_class.starts_with('*') {
            let pattern = &self.event_class[1..];
            event_class_name.ends_with(pattern)
        } else if self.event_class.ends_with('*') {
            let pattern = &self.event_class[..self.event_class.len() - 1];
            event_class_name.starts_with(pattern)
        } else {
            event_class_name == self.event_class
        }
    }
}

