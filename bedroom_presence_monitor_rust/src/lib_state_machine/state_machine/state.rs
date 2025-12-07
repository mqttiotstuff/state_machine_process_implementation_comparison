/// Represents a state in the state machine
#[derive(Debug, Clone)]
pub struct State {
    pub name: String,
    pub description: Option<String>,
    pub initial: bool,
    pub evaluate: Option<String>, // Optional evaluation expression
}

impl State {
    pub fn new(name: String, description: Option<String>, initial: bool) -> Self {
        Self {
            name,
            description,
            initial,
            evaluate: None,
        }
    }
}

