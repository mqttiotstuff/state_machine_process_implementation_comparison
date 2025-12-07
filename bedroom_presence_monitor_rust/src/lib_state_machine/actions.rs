use serde_json::Value;

/// Represents an action that can be executed during state transitions or event handling
#[derive(Debug, Clone)]
pub enum Action {
    UpdateContext {
        params: Value, // JSON object with key-value pairs to update
        condition: Option<String>,
    },
    CancelTimer {
        timers: Vec<String>,
        condition: Option<String>,
    },
    ResetTimer {
        timers: Vec<String>,
        condition: Option<String>,
    },
    StartTimer {
        timers: Vec<String>,
        condition: Option<String>,
    },
    SetFlag {
        params: Value, // JSON object with flag name-value pairs
        condition: Option<String>,
    },
    TriggerTransition {
        event: Value,
        event_class: String,
        callback: Option<String>,
        condition: Option<String>,
    },
}

impl Action {
    /// Check if action has a condition
    pub fn has_condition(&self) -> bool {
        match self {
            Action::UpdateContext { condition, .. } => condition.is_some(),
            Action::CancelTimer { condition, .. } => condition.is_some(),
            Action::ResetTimer { condition, .. } => condition.is_some(),
            Action::StartTimer { condition, .. } => condition.is_some(),
            Action::SetFlag { condition, .. } => condition.is_some(),
            Action::TriggerTransition { condition, .. } => condition.is_some(),
        }
    }

    /// Get the condition string
    pub fn condition(&self) -> Option<&String> {
        match self {
            Action::UpdateContext { condition, .. } => condition.as_ref(),
            Action::CancelTimer { condition, .. } => condition.as_ref(),
            Action::ResetTimer { condition, .. } => condition.as_ref(),
            Action::StartTimer { condition, .. } => condition.as_ref(),
            Action::SetFlag { condition, .. } => condition.as_ref(),
            Action::TriggerTransition { condition, .. } => condition.as_ref(),
        }
    }

    /// Get action type as string
    pub fn action_type(&self) -> &str {
        match self {
            Action::UpdateContext { .. } => "update_context",
            Action::CancelTimer { .. } => "cancel_timer",
            Action::ResetTimer { .. } => "reset_timer",
            Action::StartTimer { .. } => "start_timer",
            Action::SetFlag { .. } => "set_flag",
            Action::TriggerTransition { .. } => "trigger_transition",
        }
    }

    /// Create from JSON representation
    pub fn from_json(value: &Value) -> Option<Self> {
        let action_type = value.get("type")?.as_str()?;
        let params = value.get("params")?.clone();
        let condition = value.get("condition").and_then(|v| v.as_str()).map(|s| s.to_string());

        match action_type {
            "update_context" => {
                Some(Action::UpdateContext { params, condition })
            }
            "cancel_timer" | "stop_timer" => {
                let timers = params.get("timers")?
                    .as_array()?
                    .iter()
                    .filter_map(|v| v.as_str().map(|s| s.to_string()))
                    .collect();
                Some(Action::CancelTimer { timers, condition })
            }
            "reset_timer" => {
                let timers = params.get("timers")?
                    .as_array()?
                    .iter()
                    .filter_map(|v| v.as_str().map(|s| s.to_string()))
                    .collect();
                Some(Action::ResetTimer { timers, condition })
            }
            "start_timer" => {
                let timers = params.get("timers")?
                    .as_array()?
                    .iter()
                    .filter_map(|v| v.as_str().map(|s| s.to_string()))
                    .collect();
                Some(Action::StartTimer { timers, condition })
            }
            "set_flag" => {
                Some(Action::SetFlag { params, condition })
            }
            "trigger_transition" => {
                let event = params.get("event")?.clone();
                let event_class = params.get("event_class")?
                    .as_str()?
                    .to_string();
                let callback = params.get("callback")
                    .and_then(|v| v.as_str())
                    .map(|s| s.to_string());
                Some(Action::TriggerTransition { event, event_class, callback, condition })
            }
            _ => None,
        }
    }
}

/// Action execution context
pub struct ActionContext {
    pub topic: String,
    pub instance: Value,
    pub transition: Option<Value>,
    pub state: Option<String>,
    pub context_vars: std::collections::HashMap<String, Value>,
}

impl ActionContext {
    pub fn new(topic: String, instance: Value) -> Self {
        Self {
            topic,
            instance,
            transition: None,
            state: None,
            context_vars: std::collections::HashMap::new(),
        }
    }

    pub fn with_transition(mut self, transition: Value) -> Self {
        self.transition = Some(transition);
        self
    }

    pub fn with_state(mut self, state: String) -> Self {
        self.state = Some(state);
        self
    }

    pub fn with_context_vars(mut self, vars: std::collections::HashMap<String, Value>) -> Self {
        self.context_vars = vars;
        self
    }
}
