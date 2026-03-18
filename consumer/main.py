import asyncio
import json
import logging
from aiokafka import AIOKafkaConsumer
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.future import select
from datetime import datetime

from app.db.models import URL, ClickEvent
from app.core.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

async def consume():
    consumer = AIOKafkaConsumer(
        "url_clicks",
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id="analytics_group",
        value_deserializer=lambda m: json.loads(m.decode('utf-8')) if m else None,
        auto_offset_reset="earliest"
    )
    
    await consumer.start()
    try:
        async for msg in consumer:
            data = msg.value
            if not data:
                continue
                
            short_code = data.get("short_code")
            logger.info(f"Consumed event for {short_code}")
            
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(URL).where(URL.short_code == short_code))
                url = result.scalar_one_or_none()
                
                if url:
                    url.click_count += 1
                    
                    click_event = ClickEvent(
                        url_id=url.id,
                        timestamp=datetime.fromisoformat(data.get("timestamp")),
                        ip_address=data.get("ip_address"),
                        user_agent=data.get("user_agent"),
                        referrer=data.get("referrer")
                    )
                    session.add(click_event)
                    await session.commit()
    finally:
        await consumer.stop()

if __name__ == "__main__":
    asyncio.run(consume())
