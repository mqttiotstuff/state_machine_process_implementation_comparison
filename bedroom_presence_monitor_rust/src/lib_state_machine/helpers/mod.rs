use serde_json::Value;
use std::collections::HashMap;
use rhai::{Engine, Scope};
use regex;

#[cfg(test)]
mod tests;

/// Evaluation context for condition evaluation
#[derive(Debug, Clone)]
pub struct EvaluationContext {
    pub instance: Value,
    pub topic: String,
    pub state: Option<String>,
    pub context_vars: HashMap<String, Value>,
    pub timer_data: HashMap<String, Value>,
}

impl EvaluationContext {
    pub fn new(instance: Value, topic: String) -> Self {
        Self {
            instance,
            topic,
            state: None,
            context_vars: HashMap::new(),
            timer_data: HashMap::new(),
        }
    }

    pub fn with_state(mut self, state: String) -> Self {
        self.state = Some(state);
        self
    }

    pub fn with_context_vars(mut self, vars: HashMap<String, Value>) -> Self {
        self.context_vars = vars;
        self
    }
}

/// Helper function: Check if instance is a sensor event with the specified value
pub fn is_sensor_event(instance: &Value, sensor: &str, value: i32, topic: &str) -> bool {
    // Check if topic matches sensor pattern
    if !topic.contains(sensor) {
        return false;
    }

    // Try to get value from instance
    let instance_value = if sensor == "body" {
        instance.get("body")
            .or_else(|| instance.get("data").and_then(|d| d.get("value")))
            .and_then(|v| v.as_i64())
            .map(|v| v as i32)
    } else if sensor == "health" {
        instance.get("health")
            .or_else(|| instance.get("data").and_then(|d| d.get("value")))
            .and_then(|v| v.as_i64())
            .map(|v| v as i32)
    } else {
        instance.get(sensor)
            .or_else(|| instance.get("data").and_then(|d| d.get(sensor)))
            .and_then(|v| v.as_i64())
            .map(|v| v as i32)
    };

    instance_value.map(|v| v == value).unwrap_or(false)
}

/// Helper function: Get sensor value from instance
pub fn get_sensor_value(instance: &Value, sensor: &str, topic: &str) -> Option<i32> {
    if !topic.contains(sensor) {
        return None;
    }

    if sensor == "body" {
        instance.get("body")
            .or_else(|| instance.get("data").and_then(|d| d.get("value")))
            .and_then(|v| v.as_i64())
            .map(|v| v as i32)
    } else if sensor == "health" {
        instance.get("health")
            .or_else(|| instance.get("data").and_then(|d| d.get("value")))
            .and_then(|v| v.as_i64())
            .map(|v| v as i32)
    } else {
        instance.get(sensor)
            .or_else(|| instance.get("data").and_then(|d| d.get(sensor)))
            .and_then(|v| v.as_i64())
            .map(|v| v as i32)
    }
}

/// Helper function: Check if topic matches a pattern
pub fn matches_topic(pattern: &str, topic: &str) -> bool {
    topic.contains(pattern)
}

/// Helper function: Check if trigger matches timer names
pub fn is_timer(trigger: &str, timers: &[&str]) -> bool {
    timers.contains(&trigger)
}

/// Helper function: Check if health sensor indicates unhealthy state
pub fn is_health_unhealthy(instance: &Value, min_healthy_bytes: i32) -> bool {
    let health_value = instance.get("health")
        .or_else(|| instance.get("data").and_then(|d| d.get("value")))
        .and_then(|v| v.as_i64())
        .map(|v| v as i32)
        .unwrap_or(1);

    health_value < min_healthy_bytes
}

/// Create a Rhai engine with helper functions registered
pub fn create_expression_engine(_context: &EvaluationContext) -> Engine {
    let mut engine = Engine::new();
    
    // Register helper functions - instance is passed as JSON string
    engine.register_fn("is_sensor_event", |instance_json: rhai::ImmutableString, sensor: &str, value: i64, topic: &str| -> bool {
        let instance_value: Value = serde_json::from_str(instance_json.as_str()).unwrap_or(Value::Null);
        is_sensor_event(&instance_value, sensor, value as i32, topic)
    });
    
    engine.register_fn("get_sensor_value", |instance_json: rhai::ImmutableString, sensor: &str, topic: &str| -> Option<i64> {
        let instance_value: Value = serde_json::from_str(instance_json.as_str()).unwrap_or(Value::Null);
        get_sensor_value(&instance_value, sensor, topic).map(|v| v as i64)
    });
    
    engine.register_fn("matches_topic", matches_topic);
    
    engine.register_fn("is_timer", |trigger: &str, timers: rhai::Array| -> bool {
        let timer_vec: Vec<String> = timers.iter()
            .filter_map(|v| v.clone().try_cast::<String>())
            .collect();
        let timer_refs: Vec<&str> = timer_vec.iter().map(|s| s.as_str()).collect();
        is_timer(trigger, &timer_refs)
    });
    
    engine.register_fn("is_health_unhealthy", |instance_json: rhai::ImmutableString, min_bytes: i64| -> bool {
        let instance_value: Value = serde_json::from_str(instance_json.as_str()).unwrap_or(Value::Null);
        is_health_unhealthy(&instance_value, min_bytes as i32)
    });
    
    engine
}

/// Evaluate a condition string using Rhai expression engine
pub fn evaluate_condition(condition: &str, context: &EvaluationContext) -> bool {
    let engine = create_expression_engine(context);
    let mut scope = Scope::new();
    
    // Convert context to Rhai variables
    let instance_str = serde_json::to_string(&context.instance).unwrap_or_else(|_| "null".to_string());
    scope.push("instance", instance_str.clone());
    scope.push("topic", context.topic.clone());
    
    // Add trigger from instance if available
    let trigger = context.instance
        .get("trigger")
        .and_then(|v| v.as_str())
        .map(|s| s.to_string())
        .unwrap_or_else(|| "".to_string());
    scope.push("trigger", trigger);
    
    if let Some(ref state) = context.state {
        scope.push("state", state.clone());
    } else {
        scope.push("state", "");
    }
    
    // Add context variables
    for (key, value) in &context.context_vars {
        if let Some(num) = value.as_i64() {
            scope.push(key.clone(), num);
        } else if let Some(b) = value.as_bool() {
            scope.push(key.clone(), b);
        } else if let Some(s) = value.as_str() {
            scope.push(key.clone(), s.to_string());
        } else if value.is_null() {
            scope.push(key.clone(), ());
        }
    }
    
    // Transform Python-like syntax to Rhai syntax
    let rhai_condition = transform_condition_to_rhai(condition);
    
    // Evaluate
    match engine.eval_with_scope::<bool>(&mut scope, &rhai_condition) {
        Ok(result) => {
            tracing::debug!("Condition '{}' (transformed: '{}') evaluated to: {}", 
                condition, rhai_condition, result);
            result
        }
        Err(e) => {
            tracing::warn!("Error evaluating condition '{}': {:?}", condition, e);
            tracing::warn!("Transformed to: {}", rhai_condition);
            tracing::warn!("Context: instance={}, topic={}, state={:?}", 
                serde_json::to_string(&context.instance).unwrap_or_default(),
                context.topic,
                context.state);
            false // Fail-safe: return false on error
        }
    }
}

/// Transform Python-like condition syntax to Rhai syntax
fn transform_condition_to_rhai(condition: &str) -> String {
    let mut result = condition.to_string();
    
    // Replace Python function calls with Rhai syntax
    // is_sensor_event('body', 1) -> is_sensor_event(instance, "body", 1, topic)
    result = regex::Regex::new(r"is_sensor_event\s*\(\s*'([^']+)'\s*,\s*(\d+)\s*\)")
        .unwrap()
        .replace_all(&result, |caps: &regex::Captures| {
            format!("is_sensor_event(instance, \"{}\", {}, topic)", 
                caps.get(1).unwrap().as_str(),
                caps.get(2).unwrap().as_str())
        })
        .to_string();
    
    // get_sensor_value('body') -> get_sensor_value(instance, "body", topic)
    result = regex::Regex::new(r"get_sensor_value\s*\(\s*'([^']+)'\s*\)")
        .unwrap()
        .replace_all(&result, |caps: &regex::Captures| {
            format!("get_sensor_value(instance, \"{}\", topic)", 
                caps.get(1).unwrap().as_str())
        })
        .to_string();
    
    // matches_topic('health') -> matches_topic("health", topic)
    result = regex::Regex::new(r"matches_topic\s*\(\s*'([^']+)'\s*\)")
        .unwrap()
        .replace_all(&result, |caps: &regex::Captures| {
            format!("matches_topic(\"{}\", topic)", 
                caps.get(1).unwrap().as_str())
        })
        .to_string();
    
    // is_timer('timer1', 'timer2') -> is_timer(trigger, ["timer1", "timer2"])
    // Extract all timer names from the call
    let timer_re = regex::Regex::new(r"is_timer\s*\(\s*'([^']+)'(?:\s*,\s*'([^']+)')*\)").unwrap();
    if let Some(caps) = timer_re.captures(&result) {
        let mut timers = vec![caps.get(1).unwrap().as_str().to_string()];
        for i in 2.. {
            if let Some(m) = caps.get(i) {
                timers.push(m.as_str().to_string());
            } else {
                break;
            }
        }
        let timer_array = timers.iter()
            .map(|t| format!("\"{}\"", t))
            .collect::<Vec<_>>()
            .join(", ");
        let full_match = caps.get(0).unwrap().as_str();
        result = result.replace(full_match, &format!("is_timer(trigger, [{}])", timer_array));
    }
    
    // Replace Python 'is None' with Rhai '== ()'
    result = result.replace(" is None", " == ()");
    result = result.replace("== None", "== ()");
    
    // Replace Python 'and' with Rhai '&&'
    result = result.replace(" and ", " && ");
    
    // Replace Python 'or' with Rhai '||'
    result = result.replace(" or ", " || ");
    
    // Replace Python 'not ' with Rhai '!'
    result = regex::Regex::new(r"\bnot\s+")
        .unwrap()
        .replace_all(&result, "!")
        .to_string();
    
    // Replace Python string comparisons: 'value' -> "value"
    result = regex::Regex::new(r"'([^']+)'")
        .unwrap()
        .replace_all(&result, r#""$1""#)
        .to_string();
    
    result
}
