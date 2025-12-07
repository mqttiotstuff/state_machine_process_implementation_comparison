/// Represents a timer configuration in the state machine
#[derive(Debug, Clone)]
pub struct Timer {
    pub name: String,
    pub state: String,
    pub duration_seconds: u64,
    pub trigger_transition: String,
    pub description: Option<String>,
    pub check_condition: Option<String>,
    pub reset_condition: Option<String>,
    pub event_data: serde_json::Value,
}

impl Timer {
    pub fn new(
        name: String,
        state: String,
        duration_seconds: u64,
        trigger_transition: String,
    ) -> Self {
        Self {
            name,
            state,
            duration_seconds,
            trigger_transition,
            description: None,
            check_condition: None,
            reset_condition: None,
            event_data: serde_json::json!({}),
        }
    }

    pub fn with_event_data(mut self, event_data: serde_json::Value) -> Self {
        self.event_data = event_data;
        self
    }

    pub fn with_check_condition(mut self, condition: String) -> Self {
        self.check_condition = Some(condition);
        self
    }

    pub fn with_description(mut self, description: String) -> Self {
        self.description = Some(description);
        self
    }
}

