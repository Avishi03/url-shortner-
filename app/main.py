from fastapi import FastAPI, Request
from prometheus_client import make_asgi_app, Counter, Histogram
import time
import logging

from app.api import auth, urls, redirect, analytics
from app.db.session import engine
from app.db.models import Base
from app.services.kafka_producer import producer

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter('request_count', 'App Request Count', ['method', 'endpoint', 'http_status'])
REQUEST_LATENCY = Histogram('request_latency_seconds', 'Request latency', ['endpoint'])

app = FastAPI(title="URL Shortener API")

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

@app.middleware("http")
async def prometheus_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    # Do not count metrics for /metrics
    if request.url.path != "/metrics":
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            http_status=response.status_code
        ).inc()
        REQUEST_LATENCY.labels(endpoint=request.url.path).observe(process_time)
        
    return response

@app.on_event("startup")
async def startup_event():
    logger.info("Starting up FastAPI application...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down application...")
    if producer:
        await producer.stop()

# Include Routers
app.include_router(auth.router)
app.include_router(urls.router)
app.include_router(analytics.router)
# The redirect router catches everything at the root, so include it last
app.include_router(redirect.router)
