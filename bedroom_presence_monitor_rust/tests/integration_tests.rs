/// Integration tests for the bedroom_presence_monitor
use bedroom_presence_monitor::*;
use serde_json::json;
use std::sync::Arc;
use tokio::sync::Mutex;

#[tokio::test]
async fn test_state_machine_transitions() {
    use lib_state_machine::state_machine::*;
    
    let mut sm = StateMachine::new("test".to_string(), "home/esp04".to_string());
    
    // Add states
    sm.add_state(State::new("EMPTY".to_string(), None, true));
    sm.add_state(State::new("OCCUPIED".to_string(), None, false));
    
    // Add transition: EMPTY -> OCCUPIED on body=1
    sm.add_transition(Transition::new(
        "EMPTY".to_string(),
        "OCCUPIED".to_string(),
        "*Event".to_string(),
        Some("is_sensor_event('body', 1)".to_string()),
    ));
    
    sm.validate().unwrap();
    
    // Test transition
    let instance = json!({
        "body": 1,
        "data": {"value": 1}
    });
    
    let result = sm.process_event(instance, "SensorsBodyEvent", "home/esp04/sensors/body");
    assert!(result.is_ok());
    assert!(result.unwrap().is_some());
    assert_eq!(sm.get_current_state(), Some(&"OCCUPIED".to_string()));
}

#[tokio::test]
async fn test_ingester_body_event() {
    let ingester = HomeEsp04PayloadIngester::new("home/esp04".to_string());
    
    let result = ingester.ingest(
        "home/esp04/sensors/body",
        "1",
        None
    ).unwrap();
    
    match result {
        IngestResult::Event { instance, event_class } => {
            assert_eq!(event_class, "SensorsBodyEvent");
            assert_eq!(instance.get("body").and_then(|v| v.as_i64()), Some(1));
        }
        _ => panic!("Expected event"),
    }
}

#[tokio::test]
async fn test_ingester_health_state() {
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

#[tokio::test]
async fn test_timer_manager_basic() {
    use lib_state_machine::state_machine::*;
    use lib_state_machine::timer_manager::TimerManager;
    
    let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
    sm.add_state(State::new("OCCUPIED".to_string(), None, true));
    sm.add_timer(Timer::new(
        "test_timer".to_string(),
        "OCCUPIED".to_string(),
        1,
        "OCCUPIED->EMPTY".to_string(),
    ));
    sm.validate().unwrap();
    
    let sm_arc = Arc::new(Mutex::new(sm));
    let tm = TimerManager::new(sm_arc.clone(), None, None);
    
    let timers = sm_arc.lock().await.get_timers().to_vec();
    tm.start_timer("test_timer", &timers).await;
    assert!(tm.is_active("test_timer").await);
    
    tm.stop_timer("test_timer").await;
    tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
    assert!(!tm.is_active("test_timer").await);
}

