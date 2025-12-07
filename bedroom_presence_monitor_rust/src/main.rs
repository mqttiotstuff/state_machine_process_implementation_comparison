use bedroom_presence_monitor::*;
use clap::Parser;
use serde_json::json;
use tokio::sync::Mutex;
use tracing::{info, error, warn};
use std::sync::Arc;

#[derive(Parser, Debug)]
#[command(name = "bedroom_presence_monitor")]
#[command(about = "Bedroom Presence State Machine Monitor")]
struct Args {
    #[arg(long, default_value = "192.168.4.16")]
    broker: String,

    #[arg(long, default_value_t = 1883)]
    port: u16,

    #[arg(long)]
    username: Option<String>,

    #[arg(long)]
    password: Option<String>,
}

fn main() -> Result<(), anyhow::Error> {
    // Initialize tracing
    tracing_subscriber::fmt()
        .with_env_filter("bedroom_presence_monitor=info")
        .init();

    // Create optimized Tokio runtime for I/O-bound workload
    // Using minimal worker threads (1-2) reduces context switches
    // while still allowing spawned tasks (timers) to run
    let rt = tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2)  // Minimal threads for I/O-bound workload
        .max_blocking_threads(1)  // Limit blocking threads
        .thread_name("bedroom-presence")
        .thread_stack_size(3 * 1024 * 1024)  // 3MB stack (smaller than default)
        .enable_all()
        .build()?;
    
    rt.block_on(async_main())
}

async fn async_main() -> Result<(), anyhow::Error> {

    let args = Args::parse();

    info!("Building state machine...");

    // Build state machine
    let mut state_machine = build_state_machine();
    state_machine.validate().map_err(|e| anyhow::anyhow!("{}", e))?;

    info!("State machine built successfully");

    // Create ingester
    let ingester = HomeEsp04PayloadIngester::new("home/esp04".to_string());

    // Create MQTT client
    let (mqtt_client, mut event_loop) = MqttClient::new(
        &args.broker,
        args.port,
        "bedroom_presence_monitor",
        args.username.as_deref(),
        args.password.as_deref(),
    )
    .await?;

    info!("Connected to MQTT broker {}:{}", args.broker, args.port);

    // Subscribe to topics
    mqtt_client.subscribe("home/esp04/sensors/+").await?;
    info!("Subscribed to home/esp04/sensors/+");

    // State topic for publishing
    let state_topic = "analysis/bedroom_presence_monitor";

    // Shared state machine (wrapped in Arc<Mutex> for async access)
    let state_machine_arc = Arc::new(Mutex::new(state_machine));
    
    // Create timer manager
    let timer_manager = Arc::new(TimerManager::new(
        Arc::clone(&state_machine_arc),
        None,
        None,
    ));
    
    // Create action executor
    let action_executor = Arc::new(ActionExecutor::new(
        Arc::clone(&state_machine_arc),
        Some(Arc::clone(&timer_manager)),
    ));
    
    // Create event handler executor
    let event_handler_executor = Arc::new(EventHandlerExecutor::new(
        ActionExecutor::new(
            Arc::clone(&state_machine_arc),
            Some(Arc::clone(&timer_manager)),
        )
    ));
    
    // Shared MQTT client for publishing
    let mqtt_client = Mutex::new(mqtt_client);

    // Channel for timer events to be processed in main loop
    let (timer_event_tx, mut timer_event_rx) = tokio::sync::mpsc::unbounded_channel::<(serde_json::Value, String, String)>();

    // Create timer manager with channel for timer events
    let timer_manager = Arc::new(
        TimerManager::new(
            Arc::clone(&state_machine_arc),
            None,
            None,
        )
        .with_timer_event_channel(timer_event_tx)
    );

    info!("Starting event loop...");
    
    // Start timers for initial state
    {
        let sm = state_machine_arc.lock().await;
        if let Some(initial_state) = sm.get_current_state().cloned() {
            info!("⏱ Starting timers for initial state: {}", initial_state);
            drop(sm);
            timer_manager.start_timers_for_state(&initial_state).await;
        }
    }

    // Timer check interval - check timers every 100ms (much less frequent than before)
    // This is more efficient than the 10ms interval and reduces context switches
    let mut timer_check_interval = tokio::time::interval(tokio::time::Duration::from_millis(100));
    timer_check_interval.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);

    loop {
        tokio::select! {
            // Process MQTT events
            mqtt_event = event_loop.poll() => {
                match mqtt_event {
                    Ok(rumqttc::Event::Incoming(rumqttc::Packet::Publish(publish))) => {
                        let topic = publish.topic;
                        let payload = String::from_utf8_lossy(&publish.payload).to_string();

                        info!("📥 Received message on {}: {}", topic, payload);

                        // Process message through ingester
                        match ingester.ingest(&topic, &payload, None) {
                            Ok(ingest_result) => {
                                let (event_instance, event_class) = match ingest_result {
                                    IngestResult::Event { instance, event_class } => (instance, event_class),
                                    IngestResult::State { instance } => {
                                        (instance, "StateEvent".to_string())
                                    }
                                };

                                // Process event through main pipeline
                                process_event(
                                    &state_machine_arc,
                                    &timer_manager,
                                    &action_executor,
                                    &event_handler_executor,
                                    &mqtt_client,
                                    &state_topic,
                                    event_instance,
                                    event_class,
                                    topic,
                                ).await;
                            }
                            Err(e) => {
                                warn!("Failed to ingest message: {}", e);
                            }
                        }
                    }
                    Ok(rumqttc::Event::Incoming(_)) => {
                        // Other incoming packets, ignore
                    }
                    Ok(rumqttc::Event::Outgoing(_)) => {
                        // Outgoing events, can be ignored
                    }
                    Err(e) => {
                        error!("MQTT error: {}", e);
                        tokio::time::sleep(tokio::time::Duration::from_secs(5)).await;
                    }
                }
            }
            // Process timer events
            Some((event_instance, event_class, topic)) = timer_event_rx.recv() => {
                info!("⏰ Processing timer event: class={}, topic={}", event_class, topic);
                process_event(
                    &state_machine_arc,
                    &timer_manager,
                    &action_executor,
                    &event_handler_executor,
                    &mqtt_client,
                    &state_topic,
                    event_instance,
                    event_class,
                    topic,
                ).await;
            }
            // Check timers periodically (every 100ms instead of 10ms)
            _ = timer_check_interval.tick() => {
                // Check for expired timers and fire them
                let fired_count = timer_manager.check_timers().await;
                if fired_count > 0 {
                    tracing::debug!("Fired {} expired timer(s)", fired_count);
                }
            }
        }
    }
}

async fn process_event(
    state_machine_arc: &Arc<Mutex<StateMachine>>,
    timer_manager: &Arc<TimerManager>,
    action_executor: &Arc<ActionExecutor>,
    event_handler_executor: &Arc<EventHandlerExecutor>,
    mqtt_client: &Mutex<MqttClient>,
    state_topic: &str,
    event_instance: serde_json::Value,
    event_class: String,
    topic: String,
) {
    // Process through state machine
    let sm = state_machine_arc.lock().await;
    let old_state = sm.get_current_state().cloned();
    let context_vars = sm.context_variables.clone();
    drop(sm);

    info!("Processing event: class={}, state={}, instance={}", 
        event_class, 
        old_state.as_deref().unwrap_or("None"),
        serde_json::to_string(&event_instance).unwrap_or_default());

    // Execute event handlers BEFORE processing transitions
    let sm = state_machine_arc.lock().await;
    let handlers = sm.get_event_handlers().to_vec();
    let current_state_for_handlers = sm.get_current_state().cloned();
    let context_vars_for_handlers = sm.context_variables.clone();
    drop(sm);

    if !handlers.is_empty() {
        if let Err(e) = event_handler_executor.execute_event_handlers(
            &handlers,
            &event_class,
            &event_instance,
            &topic,
            current_state_for_handlers.as_ref(),
            &context_vars_for_handlers,
        ).await {
            warn!("Error executing event handlers: {}", e);
        }
    }

    let mut sm = state_machine_arc.lock().await;
    let transition_result = sm.process_event(event_instance.clone(), &event_class, &topic);
    let new_state = sm.get_current_state().cloned();
    drop(sm);

    match transition_result {
        Ok(Some(transition_info)) => {
            let old_state_str = old_state.as_deref().unwrap_or("None");
            let new_state_str = new_state.as_deref().unwrap_or("None");
            
            info!(
                "State: {} -> {}",
                old_state_str,
                new_state_str
            );

            // Stop timers for old state, start timers for new state
            if old_state_str != "None" && new_state_str != "None" && old_state_str != new_state_str {
                timer_manager.stop_timers_for_state(old_state_str).await;
                if let Some(new_state_val) = &new_state {
                    timer_manager.start_timers_for_state(new_state_val).await;
                    info!("⏱ Started timers for state: {}", new_state_val);
                }
            }

            // Execute actions if present
            if let Some(actions_array) = transition_info.get("actions").and_then(|v| v.as_array()) {
                let actions: Vec<Action> = actions_array.iter()
                    .filter_map(|a| Action::from_json(a))
                    .collect();
                
                if !actions.is_empty() {
                    let action_context = ActionContext::new(topic.clone(), event_instance.clone())
                        .with_state(new_state.as_ref().unwrap_or(&"".to_string()).clone())
                        .with_transition(transition_info.clone())
                        .with_context_vars(context_vars);
                    
                    if let Err(e) = action_executor.execute_actions(&actions, &action_context).await {
                        warn!("Error executing actions: {}", e);
                    }
                }
            }

            // Publish state change
            let state_info = json!({
                "state_machine": "bedroom_presence_monitor",
                "current_state": new_state,
                "timestamp": chrono::Utc::now().to_rfc3339(),
                "change": transition_info,
                "topic": topic
            });

            let client = mqtt_client.lock().await;
            if let Err(e) = client
                .publish(state_topic, &state_info.to_string())
                .await
            {
                error!("Failed to publish state change: {}", e);
            } else {
                info!("📤 Published state change to {}", state_topic);
            }
        }
        Ok(None) => {
            info!("No state transition");
        }
        Err(e) => {
            error!("Error processing event: {}", e);
        }
    }
}

fn build_state_machine() -> bedroom_presence_monitor::lib_state_machine::state_machine::StateMachine {
    use bedroom_presence_monitor::lib_state_machine::state_machine::*;

    let mut sm = StateMachine::new(
        "bedroom_presence_monitor".to_string(),
        "home/esp04".to_string(),
    );

    // Set context variables
    sm.set_context_variable("min_healthy_memory_bytes".to_string(), json!(2000));
    sm.set_context_variable(
        "pending_empty_transition".to_string(),
        json!(false),
    );
    sm.set_context_variable("last_body_detection_time".to_string(), json!(null));

    // Define states
    sm.add_state(State::new(
        "EMPTY".to_string(),
        Some("Bedroom is empty - no body detected".to_string()),
        true, // initial
    ));
    sm.add_state(State::new(
        "OCCUPIED".to_string(),
        Some("Bedroom is occupied - body detected".to_string()),
        false,
    ));
    sm.add_state(State::new(
        "UNKNOWN".to_string(),
        Some("Device health issue or no recent data".to_string()),
        false,
    ));

    // Define transitions
    // EMPTY -> OCCUPIED
    sm.add_transition(Transition::new(
        "EMPTY".to_string(),
        "OCCUPIED".to_string(),
        "*Event".to_string(),
        Some("is_sensor_event('body', 1)".to_string()),
    ));

    // OCCUPIED -> EMPTY (timer triggered)
    sm.add_transition(Transition::new(
        "OCCUPIED".to_string(),
        "EMPTY".to_string(),
        "*Event".to_string(),
        Some("is_timer('inactivity_timeout', 'empty_delay', 'immediate_empty')".to_string()),
    ));

    // EMPTY -> UNKNOWN
    sm.add_transition(Transition::new(
        "EMPTY".to_string(),
        "UNKNOWN".to_string(),
        "*Event".to_string(),
        Some("is_sensor_event('health', 0)".to_string()),
    ));

    // OCCUPIED -> UNKNOWN
    sm.add_transition(Transition::new(
        "OCCUPIED".to_string(),
        "UNKNOWN".to_string(),
        "*Event".to_string(),
        Some("is_sensor_event('health', 0)".to_string()),
    ));

    // UNKNOWN -> EMPTY
    sm.add_transition(Transition::new(
        "UNKNOWN".to_string(),
        "EMPTY".to_string(),
        "*Event".to_string(),
        Some("is_sensor_event('health', 1) and (get_sensor_value('body') is None or is_sensor_event('body', 0))".to_string()),
    ));

    // UNKNOWN -> OCCUPIED
    sm.add_transition(Transition::new(
        "UNKNOWN".to_string(),
        "OCCUPIED".to_string(),
        "*Event".to_string(),
        Some("is_sensor_event('health', 1) and is_sensor_event('body', 1)".to_string()),
    ));

    // Define timers
    sm.add_timer(
        Timer::new(
            "inactivity_timeout".to_string(),
            "OCCUPIED".to_string(),
            30,
            "OCCUPIED->EMPTY".to_string(),
        )
        .with_event_data(json!({
            "body": 0,
            "data": {"value": 0},
            "trigger": "inactivity_timeout"
        }))
        .with_description("Inactivity timeout - transitions to EMPTY if no movement detected for 30 seconds".to_string())
    );

    sm.add_timer(
        Timer::new(
            "empty_delay".to_string(),
            "OCCUPIED".to_string(),
            30,
            "OCCUPIED->EMPTY".to_string(),
        )
        .with_event_data(json!({
            "body": 0,
            "data": {"value": 0},
            "trigger": "empty_delay"
        }))
        .with_description("Empty delay - waits 30 seconds before transitioning to EMPTY when body sensor reports 0".to_string())
    );

    // Define event handlers
    use bedroom_presence_monitor::lib_state_machine::state_machine::EventHandler;
    use bedroom_presence_monitor::lib_state_machine::actions::Action;
    
    // Event handler: body=1 (movement detected)
    sm.add_event_handler(
        EventHandler::new(
            "*Event".to_string(),
            Some("is_sensor_event('body', 1)".to_string()),
        )
        .with_description("Body sensor detected movement (body=1)".to_string())
        .with_actions(vec![
            // Clear pending empty transition flag
            Action::SetFlag {
                params: json!({"pending_empty_transition": false}),
                condition: None,
            },
            // Cancel empty_delay timer
            Action::CancelTimer {
                timers: vec!["empty_delay".to_string()],
                condition: None,
            },
            // Update last body detection time
            Action::UpdateContext {
                params: json!({"last_body_detection_time": chrono::Utc::now().to_rfc3339()}),
                condition: None,
            },
            // Reset inactivity_timeout timer (only if in OCCUPIED state and not pending empty)
            Action::ResetTimer {
                timers: vec!["inactivity_timeout".to_string()],
                condition: Some("state == 'OCCUPIED' and not pending_empty_transition".to_string()),
            },
        ])
    );

    // Event handler: body=0 (no movement)
    sm.add_event_handler(
        EventHandler::new(
            "*Event".to_string(),
            Some("is_sensor_event('body', 0)".to_string()),
        )
        .with_description("Body sensor no movement (body=0)".to_string())
        .with_actions(vec![
            // If already pending empty transition, trigger it immediately
            Action::SetFlag {
                params: json!({"pending_empty_transition": false}),
                condition: Some("state == 'OCCUPIED' and pending_empty_transition".to_string()),
            },
            Action::CancelTimer {
                timers: vec!["empty_delay".to_string()],
                condition: Some("state == 'OCCUPIED' and pending_empty_transition".to_string()),
            },
            Action::TriggerTransition {
                event: json!({
                    "topic": "delay/empty",
                    "body": 0,
                    "data": {"value": 0},
                    "trigger": "immediate_empty"
                }),
                event_class: "*Event".to_string(),
                callback: None,
                condition: Some("state == 'OCCUPIED' and pending_empty_transition".to_string()),
            },
            // First body=0 event: start delay timer
            Action::SetFlag {
                params: json!({"pending_empty_transition": true}),
                condition: Some("state == 'OCCUPIED' and not pending_empty_transition".to_string()),
            },
            Action::CancelTimer {
                timers: vec!["inactivity_timeout".to_string()],
                condition: Some("state == 'OCCUPIED' and not pending_empty_transition".to_string()),
            },
            Action::ResetTimer {
                timers: vec!["empty_delay".to_string()],
                condition: Some("state == 'OCCUPIED' and not pending_empty_transition".to_string()),
            },
            // Not in OCCUPIED: cleanup timers
            Action::CancelTimer {
                timers: vec!["empty_delay".to_string(), "inactivity_timeout".to_string()],
                condition: Some("state != 'OCCUPIED'".to_string()),
            },
            Action::UpdateContext {
                params: json!({"last_body_detection_time": null}),
                condition: Some("state != 'OCCUPIED'".to_string()),
            },
            Action::SetFlag {
                params: json!({"pending_empty_transition": false}),
                condition: Some("state != 'OCCUPIED'".to_string()),
            },
        ])
    );

    sm
}
