#[cfg(test)]
mod tests {
    use super::super::*;
    use serde_json::json;

    #[test]
    fn test_state_machine_creation() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        
        sm.add_state(State::new("STATE1".to_string(), None, true));
        sm.add_state(State::new("STATE2".to_string(), None, false));
        
        assert!(sm.validate().is_ok());
        assert_eq!(sm.get_current_state(), Some(&"STATE1".to_string()));
    }

    #[test]
    fn test_state_machine_validation_no_states() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        assert!(sm.validate().is_err());
    }

    #[test]
    fn test_state_machine_validation_no_initial() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        sm.add_state(State::new("STATE1".to_string(), None, false));
        assert!(sm.validate().is_err());
    }

    #[test]
    fn test_state_machine_validation_multiple_initial() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        sm.add_state(State::new("STATE1".to_string(), None, true));
        sm.add_state(State::new("STATE2".to_string(), None, true));
        assert!(sm.validate().is_err());
    }

    #[test]
    fn test_transition_matching() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        sm.add_state(State::new("EMPTY".to_string(), None, true));
        sm.add_state(State::new("OCCUPIED".to_string(), None, false));
        
        sm.add_transition(Transition::new(
            "EMPTY".to_string(),
            "OCCUPIED".to_string(),
            "*Event".to_string(),
            Some("is_sensor_event('body', 1)".to_string()),
        ));
        
        sm.validate().unwrap();
        
        let instance = json!({
            "body": 1,
            "data": {"value": 1}
        });
        
        let result = sm.process_event(instance, "SensorsBodyEvent", "home/esp04/sensors/body");
        assert!(result.is_ok());
        assert!(result.unwrap().is_some());
        assert_eq!(sm.get_current_state(), Some(&"OCCUPIED".to_string()));
    }

    #[test]
    fn test_transition_no_match() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        sm.add_state(State::new("EMPTY".to_string(), None, true));
        sm.add_state(State::new("OCCUPIED".to_string(), None, false));
        
        sm.add_transition(Transition::new(
            "EMPTY".to_string(),
            "OCCUPIED".to_string(),
            "*Event".to_string(),
            Some("is_sensor_event('body', 1)".to_string()),
        ));
        
        sm.validate().unwrap();
        
        let instance = json!({
            "body": 0,
            "data": {"value": 0}
        });
        
        let result = sm.process_event(instance, "SensorsBodyEvent", "home/esp04/sensors/body");
        assert!(result.is_ok());
        assert!(result.unwrap().is_none()); // No transition
        assert_eq!(sm.get_current_state(), Some(&"EMPTY".to_string())); // Still in EMPTY
    }

    #[test]
    fn test_state_history_bounded() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        sm.add_state(State::new("STATE1".to_string(), None, true));
        sm.add_state(State::new("STATE2".to_string(), None, false));
        
        sm.add_transition(Transition::new(
            "STATE1".to_string(),
            "STATE2".to_string(),
            "*Event".to_string(),
            None,
        ));
        
        sm.add_transition(Transition::new(
            "STATE2".to_string(),
            "STATE1".to_string(),
            "*Event".to_string(),
            None,
        ));
        
        sm.validate().unwrap();
        
        // Process many events to test history bounding
        for _ in 0..100 {
            let instance = json!({});
            let _ = sm.process_event(instance, "TestEvent", "test/topic");
        }
        
        // History should be bounded
        assert!(sm.state_history.len() <= 50);
    }
}
