use crate::lib_state_machine::actions::{Action, ActionContext};
use crate::lib_state_machine::helpers::{EvaluationContext, evaluate_condition};
use crate::lib_state_machine::timer_manager::TimerManager;
use crate::lib_state_machine::state_machine::StateMachine;
use serde_json::{Value, json};
use std::sync::Arc;
use tokio::sync::Mutex;
use chrono::Utc;
use tracing::{debug, warn, error};

/// Executes actions during state transitions and event handling
pub struct ActionExecutor {
    state_machine: Arc<Mutex<StateMachine>>,
    timer_manager: Option<Arc<TimerManager>>,
}

impl ActionExecutor {
    pub fn new(
        state_machine: Arc<Mutex<StateMachine>>,
        timer_manager: Option<Arc<TimerManager>>,
    ) -> Self {
        Self {
            state_machine,
            timer_manager,
        }
    }

    /// Execute a list of actions
    pub async fn execute_actions(
        &self,
        actions: &[Action],
        context: &ActionContext,
    ) -> Result<(), anyhow::Error> {
        for action in actions {
            // Check action condition if specified
            if let Some(condition) = action.condition() {
                let eval_context = self.create_evaluation_context(context);
                if !evaluate_condition(condition, &eval_context) {
                    debug!("Action {} skipped due to condition: {}", action.action_type(), condition);
                    continue;
                }
            }

            // Execute action based on type
            match action {
                Action::UpdateContext { params, .. } => {
                    self.execute_update_context(params, context).await?;
                }
                Action::CancelTimer { timers, .. } => {
                    self.execute_cancel_timer(timers).await?;
                }
                Action::ResetTimer { timers, .. } => {
                    self.execute_reset_timer(timers).await?;
                }
                Action::StartTimer { timers, .. } => {
                    self.execute_start_timer(timers).await?;
                }
                Action::SetFlag { params, .. } => {
                    self.execute_set_flag(params, context).await?;
                }
                Action::TriggerTransition { event, event_class, callback, .. } => {
                    self.execute_trigger_transition(event, event_class, callback.as_ref(), context).await?;
                }
            }
        }
        Ok(())
    }

    /// Execute update_context action
    async fn execute_update_context(
        &self,
        params: &Value,
        _context: &ActionContext,
    ) -> Result<(), anyhow::Error> {
        let params_obj = params.as_object().ok_or_else(|| {
            anyhow::anyhow!("update_context params must be an object")
        })?;

        let mut sm = self.state_machine.lock().await;

        for (key, value_expr) in params_obj {
            // Evaluate value expression if it's a string, otherwise use directly
            let value = if let Some(expr_str) = value_expr.as_str() {
                // Check if it's a special expression like "datetime.now()"
                if expr_str == "datetime.now()" {
                    json!(Utc::now().to_rfc3339())
                } else {
                    // For now, just use the string value - could be enhanced with expression evaluation
                    value_expr.clone()
                }
            } else {
                value_expr.clone()
            };

            let value_for_debug = value.clone();
            sm.set_context_variable(key.clone(), value);
            debug!("Updated context variable: {} = {:?}", key, value_for_debug);
        }

        Ok(())
    }

    /// Execute cancel_timer/stop_timer action
    async fn execute_cancel_timer(
        &self,
        timers: &[String],
    ) -> Result<(), anyhow::Error> {
        if let Some(tm) = &self.timer_manager {
            for timer_name in timers {
                tm.stop_timer(timer_name).await;
                debug!("Stopped timer: {}", timer_name);
            }
        } else {
            warn!("Timer manager not available, cannot cancel timers");
        }
        Ok(())
    }

    /// Execute reset_timer action
    async fn execute_reset_timer(
        &self,
        timers: &[String],
    ) -> Result<(), anyhow::Error> {
        if let Some(tm) = &self.timer_manager {
            let sm = self.state_machine.lock().await;
            let timer_list = sm.get_timers().to_vec();
            drop(sm);

            for timer_name in timers {
                tm.reset_timer(timer_name, &timer_list).await;
                debug!("Reset timer: {}", timer_name);
            }
        } else {
            warn!("Timer manager not available, cannot reset timers");
        }
        Ok(())
    }

    /// Execute start_timer action
    async fn execute_start_timer(
        &self,
        timers: &[String],
    ) -> Result<(), anyhow::Error> {
        if let Some(tm) = &self.timer_manager {
            let sm = self.state_machine.lock().await;
            let timer_list = sm.get_timers().to_vec();
            drop(sm);

            for timer_name in timers {
                tm.start_timer(timer_name, &timer_list).await;
                debug!("Started timer: {}", timer_name);
            }
        } else {
            warn!("Timer manager not available, cannot start timers");
        }
        Ok(())
    }

    /// Execute set_flag action
    async fn execute_set_flag(
        &self,
        params: &Value,
        _context: &ActionContext,
    ) -> Result<(), anyhow::Error> {
        let params_obj = params.as_object().ok_or_else(|| {
            anyhow::anyhow!("set_flag params must be an object")
        })?;

        let mut sm = self.state_machine.lock().await;

        for (flag_name, flag_value) in params_obj {
            let bool_value = flag_value.as_bool().unwrap_or(false);
            sm.set_context_variable(flag_name.clone(), json!(bool_value));
            debug!("Set flag: {} = {}", flag_name, bool_value);
        }

        Ok(())
    }

    /// Execute trigger_transition action
    async fn execute_trigger_transition(
        &self,
        event: &Value,
        event_class: &str,
        callback: Option<&String>,
        context: &ActionContext,
    ) -> Result<Option<Value>, anyhow::Error> {
        // Add timestamp if not present
        let mut event_data = event.clone();
        if let Some(obj) = event_data.as_object_mut() {
            if !obj.contains_key("timestamp") {
                obj.insert("timestamp".to_string(), json!(Utc::now().to_rfc3339()));
            }
        }

        // Get topic from event or use context topic
        let topic = event_data.get("topic")
            .and_then(|v| v.as_str())
            .map(|s| s.to_string())
            .unwrap_or_else(|| context.topic.clone());

        // Process the event through state machine
        let mut sm = self.state_machine.lock().await;
        match sm.process_event(event_data, event_class, &topic) {
            Ok(Some(transition_info)) => {
                debug!("Triggered transition: {:?}", transition_info);
                // TODO: Handle callback if provided
                if callback.is_some() {
                    debug!("Callback specified but not yet implemented: {:?}", callback);
                }
                Ok(Some(transition_info))
            }
            Ok(None) => {
                debug!("No transition triggered");
                Ok(None)
            }
            Err(e) => {
                error!("Error triggering transition: {}", e);
                Err(anyhow::anyhow!("Transition error: {}", e))
            }
        }
    }

    /// Create evaluation context for action conditions
    fn create_evaluation_context(&self, context: &ActionContext) -> EvaluationContext {
        let mut eval_context = EvaluationContext::new(
            context.instance.clone(),
            context.topic.clone(),
        );

        if let Some(ref state) = context.state {
            eval_context = eval_context.with_state(state.clone());
        }

        eval_context = eval_context.with_context_vars(context.context_vars.clone());

        eval_context
    }
}
