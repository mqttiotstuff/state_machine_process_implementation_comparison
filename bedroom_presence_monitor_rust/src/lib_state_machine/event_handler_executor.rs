use crate::lib_state_machine::state_machine::EventHandler;
use crate::lib_state_machine::helpers::{EvaluationContext, evaluate_condition};
use crate::lib_state_machine::actions::ActionContext;
use crate::lib_state_machine::action_executor::ActionExecutor;
use serde_json::Value;
use tracing::debug;

/// Execute event handlers for incoming events
pub struct EventHandlerExecutor {
    action_executor: ActionExecutor,
}

impl EventHandlerExecutor {
    pub fn new(action_executor: ActionExecutor) -> Self {
        Self { action_executor }
    }

    /// Execute event handlers that match the event
    pub async fn execute_event_handlers(
        &self,
        handlers: &[EventHandler],
        event_class_name: &str,
        instance: &Value,
        topic: &str,
        current_state: Option<&String>,
        context_vars: &std::collections::HashMap<String, Value>,
    ) -> Result<(), anyhow::Error> {
        for handler in handlers {
            // Check if event class matches
            if !Self::matches_event_class(&handler.event_class, event_class_name) {
                continue;
            }

            // Check if condition matches
            if let Some(ref condition) = handler.condition {
                let eval_context = EvaluationContext::new(instance.clone(), topic.to_string())
                    .with_state(current_state.cloned().unwrap_or_default())
                    .with_context_vars(context_vars.clone());

                if !evaluate_condition(condition, &eval_context) {
                    debug!("Event handler condition not met: {}", condition);
                    continue;
                }
            }

            // Execute all actions for this handler
            if !handler.actions.is_empty() {
                let action_context = ActionContext::new(topic.to_string(), instance.clone())
                    .with_state(current_state.cloned().unwrap_or_default())
                    .with_context_vars(context_vars.clone());

                self.action_executor.execute_actions(&handler.actions, &action_context).await?;
            }
        }
        Ok(())
    }

    fn matches_event_class(handler_class: &str, event_class_name: &str) -> bool {
        if handler_class.starts_with('*') {
            let pattern = &handler_class[1..];
            event_class_name.ends_with(pattern)
        } else if handler_class.ends_with('*') {
            let pattern = &handler_class[..handler_class.len() - 1];
            event_class_name.starts_with(pattern)
        } else {
            event_class_name == handler_class
        }
    }
}

