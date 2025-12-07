#[cfg(test)]
mod tests {
    use crate::lib_state_machine::timer_manager::TimerManager;
    use crate::lib_state_machine::state_machine::*;
    use std::sync::Arc;
    use tokio::sync::Mutex;
    use tokio::time::{sleep, Duration};

    #[tokio::test]
    async fn test_timer_start_stop() {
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
        
        // Give it a moment to stop
        sleep(Duration::from_millis(100)).await;
        assert!(!tm.is_active("test_timer").await);
    }

    #[tokio::test]
    async fn test_timer_reset() {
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
        
        tm.reset_timer("test_timer", &timers).await;
        assert!(tm.is_active("test_timer").await); // Should still be active after reset
    }

    #[tokio::test]
    async fn test_timer_cancel_all() {
        let mut sm = StateMachine::new("test".to_string(), "test/topic".to_string());
        sm.add_state(State::new("OCCUPIED".to_string(), None, true));
        sm.add_timer(Timer::new("timer1".to_string(), "OCCUPIED".to_string(), 1, "".to_string()));
        sm.add_timer(Timer::new("timer2".to_string(), "OCCUPIED".to_string(), 1, "".to_string()));
        sm.validate().unwrap();

        let sm_arc = Arc::new(Mutex::new(sm));
        let tm = TimerManager::new(sm_arc.clone(), None, None);

        let timers = sm_arc.lock().await.get_timers().to_vec();
        tm.start_timer("timer1", &timers).await;
        tm.start_timer("timer2", &timers).await;
        
        assert!(tm.is_active("timer1").await);
        assert!(tm.is_active("timer2").await);
        
        tm.cancel_all_timers().await;
        
        sleep(Duration::from_millis(100)).await;
        assert!(!tm.is_active("timer1").await);
        assert!(!tm.is_active("timer2").await);
    }
}
