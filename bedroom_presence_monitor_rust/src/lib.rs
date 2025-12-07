// Generic state machine library
pub mod lib_state_machine;

// Application-specific modules
pub mod mqtt_client;
pub mod ingester;
pub mod dataclasses;

// Re-export commonly used items
pub use lib_state_machine::*;
pub use mqtt_client::MqttClient;
pub use ingester::{HomeEsp04PayloadIngester, IngestResult};

