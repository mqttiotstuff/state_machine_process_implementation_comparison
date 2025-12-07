#[cfg(test)]
mod tests {
    use super::super::*;
    use serde_json::json;

    #[test]
    fn test_is_sensor_event_body() {
        let instance = json!({
            "body": 1,
            "data": {"value": 1},
            "topic": "home/esp04/sensors/body"
        });
        
        assert!(is_sensor_event(&instance, "body", 1, "home/esp04/sensors/body"));
        assert!(!is_sensor_event(&instance, "body", 0, "home/esp04/sensors/body"));
        assert!(!is_sensor_event(&instance, "health", 1, "home/esp04/sensors/body"));
    }

    #[test]
    fn test_is_sensor_event_health() {
        let instance = json!({
            "health": 0,
            "data": {"value": 0},
            "topic": "home/esp04/sensors/health"
        });
        
        assert!(is_sensor_event(&instance, "health", 0, "home/esp04/sensors/health"));
        assert!(!is_sensor_event(&instance, "health", 1, "home/esp04/sensors/health"));
    }

    #[test]
    fn test_get_sensor_value() {
        let instance = json!({
            "body": 1,
            "data": {"value": 1}
        });
        
        assert_eq!(get_sensor_value(&instance, "body", "home/esp04/sensors/body"), Some(1));
        assert_eq!(get_sensor_value(&instance, "body", "home/esp04/sensors/health"), None);
        assert_eq!(get_sensor_value(&instance, "health", "home/esp04/sensors/body"), None);
    }

    #[test]
    fn test_matches_topic() {
        assert!(matches_topic("health", "home/esp04/sensors/health"));
        assert!(matches_topic("body", "home/esp04/sensors/body"));
        assert!(!matches_topic("health", "home/esp04/sensors/body"));
    }

    #[test]
    fn test_is_timer() {
        let timers = vec!["inactivity_timeout", "empty_delay"];
        assert!(is_timer("inactivity_timeout", &timers));
        assert!(is_timer("empty_delay", &timers));
        assert!(!is_timer("other_timer", &timers));
    }

    #[test]
    fn test_is_health_unhealthy() {
        let instance = json!({
            "health": 1000,
            "data": {"value": 1000}
        });
        
        assert!(is_health_unhealthy(&instance, 2000)); // 1000 < 2000
        assert!(!is_health_unhealthy(&instance, 500));  // 1000 >= 500
    }

    #[test]
    fn test_evaluate_condition_simple() {
        let instance = json!({
            "body": 1,
            "data": {"value": 1}
        });
        
        let context = EvaluationContext::new(instance, "home/esp04/sensors/body".to_string())
            .with_state("EMPTY".to_string());
        
        // Test is_sensor_event
        assert!(evaluate_condition("is_sensor_event('body', 1)", &context));
        assert!(!evaluate_condition("is_sensor_event('body', 0)", &context));
    }

    #[test]
    fn test_evaluate_condition_with_state() {
        let instance = json!({
            "body": 1,
            "data": {"value": 1}
        });
        
        let context = EvaluationContext::new(instance, "home/esp04/sensors/body".to_string())
            .with_state("OCCUPIED".to_string());
        
        assert!(evaluate_condition("state == \"OCCUPIED\"", &context));
        assert!(!evaluate_condition("state == \"EMPTY\"", &context));
    }

    #[test]
    fn test_evaluate_condition_boolean_logic() {
        // Test OR
        let body_instance = json!({
            "body": 1,
            "data": {"value": 1}
        });
        
        let context_body = EvaluationContext::new(body_instance, "home/esp04/sensors/body".to_string())
            .with_state("UNKNOWN".to_string());
        
        assert!(evaluate_condition(
            "is_sensor_event('body', 1) || is_sensor_event('body', 0)",
            &context_body
        ));
        
        // Test NOT
        assert!(evaluate_condition(
            "!is_sensor_event('body', 0)",
            &context_body
        ));
        
        // Test AND with same sensor (simplified)
        assert!(evaluate_condition(
            "is_sensor_event('body', 1) && is_sensor_event('body', 1)",
            &context_body
        ));
    }
}
