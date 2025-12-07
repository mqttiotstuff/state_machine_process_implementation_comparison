use crate::dataclasses::SensorsBodyEvent;
use serde_json::{Value, json};

#[cfg(test)]
mod tests;

pub struct HomeEsp04PayloadIngester {
    #[allow(dead_code)]
    main_topic: String,
}

impl HomeEsp04PayloadIngester {
    pub fn new(main_topic: String) -> Self {
        Self { main_topic }
    }

    pub fn ingest(
        &self,
        topic: &str,
        payload: &str,
        timestamp: Option<&str>,
    ) -> Result<IngestResult, anyhow::Error> {
        // Parse JSON payload (try parsing as JSON first, fallback to number string)
        let parsed_data: Value = if payload.trim().starts_with('{') {
            serde_json::from_str(payload)?
        } else {
            // Try parsing as number
            if let Ok(num) = payload.trim().parse::<i32>() {
                json!({"value": num})
            } else {
                return Err(anyhow::anyhow!("Invalid payload format: {}", payload));
            }
        };

        // Determine if it's an event or state based on topic
        if topic.contains("/sensors/body") {
            // Event
            let event = SensorsBodyEvent::new(
                parsed_data.clone(),
                topic.to_string(),
                timestamp.map(|s| s.to_string()),
            );
            // Serialize to JSON and ensure body field is present
            let mut instance: Value = serde_json::to_value(&event)?;
            // Ensure body field is set from data.value if not already present
            if !instance.get("body").is_some() {
                if let Some(body_val) = parsed_data.get("value").and_then(|v| v.as_i64()) {
                    instance["body"] = json!(body_val);
                }
            }
            Ok(IngestResult::Event {
                instance,
                event_class: "SensorsBodyEvent".to_string(),
            })
        } else if topic.contains("/sensors/health") {
            // State
            let value = parsed_data
                .get("value")
                .and_then(|v| v.as_i64())
                .map(|v| v as i32)
                .unwrap_or(0);

            let state_instance = serde_json::json!({
                "field_name": "health",
                "data": {"value": value},
                "topic": topic,
                "health": value
            });

            Ok(IngestResult::State {
                instance: state_instance,
            })
        } else {
            Err(anyhow::anyhow!("Unknown topic: {}", topic))
        }
    }
}

pub enum IngestResult {
    Event {
        instance: Value,
        event_class: String,
    },
    State {
        instance: Value,
    },
}
