use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};

/// State representation for home/esp04
/// Device that holds a desk LED strip and captures sensor data (body)
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HomeEsp04State {
    pub health: Option<serde_json::Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub last_updated: Option<DateTime<Utc>>,
}

impl HomeEsp04State {
    pub fn new() -> Self {
        Self {
            health: None,
            last_updated: None,
        }
    }
}

impl Default for HomeEsp04State {
    fn default() -> Self {
        Self::new()
    }
}

/// Event from topic: home/esp04/sensors/body
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SensorsBodyEvent {
    pub data: serde_json::Value,
    #[serde(default = "default_body_topic")]
    pub topic: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub timestamp: Option<String>,
    /// Convenience field for body sensor value
    #[serde(skip)]
    pub body: Option<i32>,
}

fn default_body_topic() -> String {
    "home/esp04/sensors/body".to_string()
}

impl SensorsBodyEvent {
    pub fn new(data: serde_json::Value, topic: String, timestamp: Option<String>) -> Self {
        let body = data
            .get("value")
            .and_then(|v| v.as_i64())
            .map(|v| v as i32);
        
        let mut event = Self {
            data,
            topic,
            timestamp,
            body,
        };
        
        // Ensure body field is set for condition evaluation
        if event.body.is_none() {
            event.body = event.data
                .get("value")
                .and_then(|v| v.as_i64())
                .map(|v| v as i32);
        }
        
        event
    }
}

