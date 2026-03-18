import json
from aiokafka import AIOKafkaProducer
from app.core.config import settings

producer: AIOKafkaProducer = None

async def get_kafka_producer() -> AIOKafkaProducer:
    global producer
    if not producer:
        producer = AIOKafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        await producer.start()
    return producer

async def send_click_event(event_data: dict):
    prod = await get_kafka_producer()
    await prod.send_and_wait("url_clicks", event_data)
