"""RabbitMQ publisher/subscriber using a topic exchange."""

import json
import os
from typing import Any, Callable, Optional

import pika


class RabbitMQClient:
    EXCHANGE = "iot.sensors"
    EXCHANGE_TYPE = "topic"
    ROUTING_KEY = "sensor.climate"
    QUEUE = "iot.processing"

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        vhost: str = "/",
    ):
        self.host = host or os.getenv("RABBITMQ_HOST", "rabbitmq")
        self.port = int(port or os.getenv("RABBITMQ_PORT", "5672"))
        self.user = user or os.getenv("RABBITMQ_USER", "guest")
        self.password = password or os.getenv("RABBITMQ_PASSWORD", "guest")
        self.vhost = vhost

    def _connection_params(self) -> pika.ConnectionParameters:
        credentials = pika.PlainCredentials(self.user, self.password)
        return pika.ConnectionParameters(
            host=self.host,
            port=self.port,
            virtual_host=self.vhost,
            credentials=credentials,
            heartbeat=600,
            blocked_connection_timeout=300,
        )

    def _declare_topology(self, channel: pika.channel.Channel) -> None:
        channel.exchange_declare(
            exchange=self.EXCHANGE,
            exchange_type=self.EXCHANGE_TYPE,
            durable=True,
        )
        channel.queue_declare(queue=self.QUEUE, durable=True)
        channel.queue_bind(
            exchange=self.EXCHANGE,
            queue=self.QUEUE,
            routing_key=self.ROUTING_KEY,
        )

    def publish(self, message: dict[str, Any]) -> None:
        connection = None
        try:
            connection = pika.BlockingConnection(self._connection_params())
            channel = connection.channel()
            self._declare_topology(channel)
            channel.basic_publish(
                exchange=self.EXCHANGE,
                routing_key=self.ROUTING_KEY,
                body=json.dumps(message, default=str),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type="application/json",
                ),
            )
        except pika.exceptions.AMQPError as exc:
            raise ConnectionError(f"RabbitMQ publish failed: {exc}") from exc
        finally:
            if connection and connection.is_open:
                connection.close()

    def consume_one(self, timeout_seconds: int = 30) -> Optional[dict[str, Any]]:
        """Consume a single message from the processing queue."""
        connection = None
        result: Optional[dict[str, Any]] = None

        try:
            connection = pika.BlockingConnection(self._connection_params())
            channel = connection.channel()
            self._declare_topology(channel)

            method, properties, body = channel.basic_get(queue=self.QUEUE, auto_ack=False)
            if method:
                result = json.loads(body.decode("utf-8"))
                channel.basic_ack(delivery_tag=method.delivery_tag)
        except pika.exceptions.AMQPError as exc:
            raise ConnectionError(f"RabbitMQ consume failed: {exc}") from exc
        finally:
            if connection and connection.is_open:
                connection.close()

        return result

    def consume_callback(
        self,
        callback: Callable[[dict[str, Any]], None],
        prefetch: int = 1,
    ) -> None:
        """Blocking consumer loop (for standalone scripts)."""
        connection = pika.BlockingConnection(self._connection_params())
        channel = connection.channel()
        self._declare_topology(channel)
        channel.basic_qos(prefetch_count=prefetch)

        def _on_message(ch, method, properties, body):
            payload = json.loads(body.decode("utf-8"))
            callback(payload)
            ch.basic_ack(delivery_tag=method.delivery_tag)

        channel.basic_consume(queue=self.QUEUE, on_message_callback=_on_message)
        channel.start_consuming()
