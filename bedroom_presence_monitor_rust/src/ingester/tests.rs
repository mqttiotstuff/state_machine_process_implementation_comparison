#[cfg(test)]
mod tests {
    use super::*;
    use crate::ingester::{HomeEsp04PayloadIngester, IngestResult};
    use serde_json::json;

    #[test]
    fn test_ingest_body_event() {
        let ingester = HomeEsp04PayloadIngester::new("home/esp04".to_string());
        
        let result = ingester.ingest(
            "home/esp04/sensors/body",
            "1",
            None
        ).unwrap();
        
        match result {
            IngestResult::Event { instance, event_class } => {
                assert_eq!(event_class, "SensorsBodyEvent");
                // Body value can be in body field or data.value
                let body_val = instance.get("body")
                    .or_else(|| instance.get("data").and_then(|d| d.get("value")))
                    .and_then(|v| v.as_i64());
                assert_eq!(body_val, Some(1));
            }
            _ => panic!("Expected event"),
        }
    }

    #[test]
    fn test_ingest_health_state() {
        let ingester = HomeEsp04PayloadIngester::new("home/esp04".to_string());
        
        let result = ingester.ingest(
            "home/esp04/sensors/health",
            r#"{"value": 2000}"#,
            None
        ).unwrap();
        
        match result {
            IngestResult::State { instance } => {
                assert_eq!(instance.get("health").and_then(|v| v.as_i64()), Some(2000));
            }
            _ => panic!("Expected state"),
        }
    }

    #[test]
    fn test_ingest_json_payload() {
        let ingester = HomeEsp04PayloadIngester::new("home/esp04".to_string());
        
        let result = ingester.ingest(
            "home/esp04/sensors/body",
            r#"{"value": 1}"#,
            None
        ).unwrap();
        
        match result {
            IngestResult::Event { instance, .. } => {
                // Body value can be in body field or data.value
                let body_val = instance.get("body")
                    .or_else(|| instance.get("data").and_then(|d| d.get("value")))
                    .and_then(|v| v.as_i64());
                assert_eq!(body_val, Some(1));
            }
            _ => panic!("Expected event"),
        }
    }

    #[test]
    fn test_ingest_unknown_topic() {
        let ingester = HomeEsp04PayloadIngester::new("home/esp04".to_string());
        
        let result = ingester.ingest(
            "home/esp04/unknown/topic",
            "1",
            None
        );
        
        assert!(result.is_err());
    }
}

