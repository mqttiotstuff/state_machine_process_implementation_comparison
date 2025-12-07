use crate::lib_state_machine::state_machine::{StateMachine, Timer};
use crate::lib_state_machine::helpers::EvaluationContext;
use std::collections::HashMap;
use std::sync::Arc;
use tokio::sync::Mutex;
use std::sync::Arc as StdArc;
use tokio::time::{Duration, Instant};
use serde_json::Value;
use chrono::Utc;

#[cfg(test)]
mod tests;

pub type TimerCallback = StdArc<dyn Fn(String, Value) + Send + Sync>;

struct TimerState {
    timer: Timer,
    expires_at: Instant,
}

pub struct TimerManager {
    state_machine: Arc<Mutex<StateMachine>>,
    active_timers: Arc<Mutex<HashMap<String, TimerState>>>,
    timer_data: Arc<Mutex<HashMap<String, Value>>>,
    on_timer_callback: Option<TimerCallback>,
    evaluation_context_creator: Option<Arc<dyn Fn(Value, &str) -> EvaluationContext + Send + Sync>>,
    timer_event_tx: Option<tokio::sync::mpsc::UnboundedSender<(Value, String, String)>>,
}

impl TimerManager {
    pub fn new(
        state_machine: Arc<Mutex<StateMachine>>,
        on_timer_callback: Option<TimerCallback>,
        evaluation_context_creator: Option<StdArc<dyn Fn(Value, &str) -> EvaluationContext + Send + Sync>>,
    ) -> Self {
        Self {
            state_machine,
            active_timers: Arc::new(Mutex::new(HashMap::new())),
            timer_data: Arc::new(Mutex::new(HashMap::new())),
            on_timer_callback,
            evaluation_context_creator,
            timer_event_tx: None,
        }
    }

    pub fn with_timer_event_channel(mut self, tx: tokio::sync::mpsc::UnboundedSender<(Value, String, String)>) -> Self {
        self.timer_event_tx = Some(tx);
        self
    }

    /// Start a timer if it's configured for the current state
    /// Uses Instant-based tracking instead of spawning tasks to reduce context switches
    pub async fn start_timer(&self, timer_name: &str, timers: &[Timer]) {
        let timer = match timers.iter().find(|t| t.name == timer_name) {
            Some(t) => t.clone(),
            None => return,
        };

        let sm = self.state_machine.lock().await;
        let current_state = sm.get_current_state().cloned();
        drop(sm);

        // Check if timer applies to current state
        if current_state.as_ref() != Some(&timer.state) {
            return;
        }

        // Check if timer already active
        let mut active = self.active_timers.lock().await;
        if active.contains_key(timer_name) {
            return; // Already running
        }

        // Store timer with expiration time (no task spawning!)
        let duration_secs = timer.duration_seconds;
        let expires_at = Instant::now() + Duration::from_secs(duration_secs);
        active.insert(timer_name.to_string(), TimerState {
            timer,
            expires_at,
        });
        tracing::info!("⏱ Started timer: {} (expires in {}s, expires_at: {:?})", timer_name, duration_secs, expires_at);
    }

    /// Stop a timer
    pub async fn stop_timer(&self, timer_name: &str) {
        let mut active = self.active_timers.lock().await;
        active.remove(timer_name);
    }

    /// Reset a timer (stop and restart)
    pub async fn reset_timer(&self, timer_name: &str, timers: &[Timer]) {
        tracing::debug!("🔄 Resetting timer: {}", timer_name);
        self.stop_timer(timer_name).await;
        self.start_timer(timer_name, timers).await;
    }

    /// Cancel all timers
    pub async fn cancel_all_timers(&self) {
        let mut active = self.active_timers.lock().await;
        active.clear();
    }

    /// Check if a timer is active
    pub async fn is_active(&self, timer_name: &str) -> bool {
        let active = self.active_timers.lock().await;
        active.contains_key(timer_name)
    }

    /// Check and fire expired timers (called from main loop)
    /// Returns the number of timers that fired
    pub async fn check_timers(&self) -> usize {
        let now = Instant::now();
        let mut expired_timers = Vec::new();

        // Collect expired timers
        {
            let mut active = self.active_timers.lock().await;
            let mut to_remove = Vec::new();
            
            for (name, timer_state) in active.iter() {
                if now >= timer_state.expires_at {
                    // Check if timer should still fire
                    let sm = self.state_machine.lock().await;
                    let current_state = sm.get_current_state().cloned();
                    drop(sm);

                    if current_state.as_ref() == Some(&timer_state.timer.state) {
                        expired_timers.push((name.clone(), timer_state.timer.clone()));
                    }
                    to_remove.push(name.clone());
                }
            }

            // Remove expired timers
            for name in to_remove {
                active.remove(&name);
            }
        }

        // Fire expired timers
        let timer_event_tx = self.timer_event_tx.clone();
        for (name, timer) in &expired_timers {
            tracing::info!("⏰ Timer expired: {} (state: {})", name, timer.state);
            let state_machine = Arc::clone(&self.state_machine);
            let callback = self.on_timer_callback.as_ref().map(|cb| StdArc::clone(cb));
            let _context_creator = self.evaluation_context_creator.as_ref().map(|cc| StdArc::clone(cc));
            
            Self::trigger_timer(
                timer,
                &state_machine,
                callback.as_ref(),
                None, // Context creator not needed for timer wheel approach
                timer_event_tx.as_ref(),
            ).await;
        }

        expired_timers.len()
    }

    /// Get the time until the next timer expires (for efficient polling)
    pub async fn next_timer_duration(&self) -> Option<Duration> {
        let now = Instant::now();
        let active = self.active_timers.lock().await;
        
        active.values()
            .map(|state| state.expires_at.saturating_duration_since(now))
            .min()
    }

    /// Start all timers that apply to the given state
    pub async fn start_timers_for_state(&self, state_name: &str) {
        let sm = self.state_machine.lock().await;
        let timers = sm.get_timers().to_vec();
        let context_vars = sm.context_variables.clone();
        let current_state = sm.get_current_state().cloned();
        drop(sm);

        tracing::info!("🔍 Starting timers for state: {} (current state: {:?})", state_name, current_state);
        
        for timer in &timers {
            if timer.state == state_name {
                tracing::debug!("  Checking timer: {} (state: {})", timer.name, timer.state);
                // Check check_condition if present
                if let Some(ref check_condition) = timer.check_condition {
                    // Create evaluation context for condition
                    let timer_data = self.timer_data.lock().await;
                    let eval_context = EvaluationContext::new(
                        serde_json::json!({}),
                        format!("timer/{}", timer.name),
                    )
                    .with_state(current_state.clone().unwrap_or_default())
                    .with_context_vars(context_vars.clone());
                    drop(timer_data);
                    
                    // Evaluate condition - if false, skip starting this timer
                    if !crate::lib_state_machine::helpers::evaluate_condition(check_condition, &eval_context) {
                        tracing::debug!("Timer {} check_condition failed, skipping start", timer.name);
                        continue;
                    }
                }
                // Start timer if condition passed or no condition
                self.start_timer(&timer.name, &timers).await;
            }
        }
    }

    /// Stop all timers that apply to the given state
    pub async fn stop_timers_for_state(&self, state_name: &str) {
        let sm = self.state_machine.lock().await;
        let timers = sm.get_timers().to_vec();
        drop(sm);

        for timer in timers {
            if timer.state == state_name {
                self.stop_timer(&timer.name).await;
            }
        }
    }

    /// Trigger a timer (internal)
    async fn trigger_timer(
        timer: &Timer,
        state_machine: &Arc<Mutex<StateMachine>>,
        callback: Option<&StdArc<dyn Fn(String, Value) + Send + Sync>>,
        _context_creator: Option<&StdArc<dyn Fn(Value, &str) -> EvaluationContext + Send + Sync>>,
        timer_event_tx: Option<&tokio::sync::mpsc::UnboundedSender<(Value, String, String)>>,
    ) {
        // Create timer event
        let mut timer_event = serde_json::json!({
            "topic": format!("timer/{}", timer.name),
            "timestamp": Utc::now().to_rfc3339(),
            "trigger": timer.name.clone(), // Critical: set trigger field so is_timer() can match
        });

        // Merge event_data (this will override trigger if set in event_data, which is fine)
        if let Some(event_data) = timer.event_data.as_object() {
            for (key, value) in event_data {
                timer_event[key] = value.clone();
            }
        }
        
        // Ensure trigger is always set to timer name (in case event_data didn't have it)
        timer_event["trigger"] = serde_json::json!(timer.name);

        // Check if state changed
        let sm = state_machine.lock().await;
        let current_state = sm.get_current_state().cloned();
        drop(sm);

        if current_state.as_ref() != Some(&timer.state) {
            tracing::debug!("Timer {} fired but state changed from {} to {:?}, ignoring", 
                timer.name, timer.state, current_state);
            return; // State changed
        }

        let event_class = "*Event".to_string();
        let event_topic = format!("timer/{}", timer.name);

        // If we have a channel, send event to main loop for processing
        if let Some(tx) = timer_event_tx {
            if tx.send((timer_event.clone(), event_class.clone(), event_topic.clone())).is_ok() {
                tracing::info!("⏰ Timer '{}' fired, sent event to main loop", timer.name);
            } else {
                tracing::warn!("Failed to send timer event to channel");
            }
        } else {
            // Fallback: process directly (old behavior)
            let mut sm = state_machine.lock().await;
            if let Ok(Some(transition_info)) = sm.process_event(timer_event.clone(), &event_class, &event_topic) {
                if let Some(cb) = callback {
                    cb(timer.name.clone(), transition_info);
                }
            }
        }
    }
}
