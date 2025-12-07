// MQTT client - to be implemented
use rumqttc::{AsyncClient, MqttOptions, QoS};

pub struct MqttClient {
    client: AsyncClient,
}

impl MqttClient {
    pub async fn new(
        broker: &str,
        port: u16,
        client_id: &str,
        username: Option<&str>,
        password: Option<&str>,
    ) -> Result<(Self, rumqttc::EventLoop), anyhow::Error> {
        let mut mqttoptions = MqttOptions::new(client_id, broker, port);
        mqttoptions.set_keep_alive(std::time::Duration::from_secs(60));

        if let (Some(user), Some(pass)) = (username, password) {
            mqttoptions.set_credentials(user, pass);
        }

        let (client, event_loop) = AsyncClient::new(mqttoptions, 10);

        Ok((Self { client }, event_loop))
    }

    pub async fn subscribe(&self, topic: &str) -> Result<(), anyhow::Error> {
        self.client.subscribe(topic, QoS::AtLeastOnce).await?;
        Ok(())
    }

    pub async fn publish(&self, topic: &str, payload: &str) -> Result<(), anyhow::Error> {
        self.client
            .publish(topic, QoS::AtLeastOnce, false, payload.as_bytes())
            .await?;
        Ok(())
    }
}

