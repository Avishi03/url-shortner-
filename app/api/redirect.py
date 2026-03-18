from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime

from app.db.session import get_db
from app.db.models import URL
from app.services.cache_service import get_cached_url, set_cached_url
from app.services.kafka_producer import send_click_event

router = APIRouter(tags=["redirect"])

async def process_click(short_code: str, request: Request, background_tasks: BackgroundTasks):
    event_data = {
        "short_code": short_code,
        "timestamp": datetime.utcnow().isoformat(),
        "ip_address": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
        "referrer": request.headers.get("referer")
    }
    background_tasks.add_task(send_click_event, event_data)

@router.get("/{short_code}", response_class=RedirectResponse)
async def redirect_to_url(
    short_code: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    # 1. Check Redis Cache
    cached_url = await get_cached_url(short_code)
    if cached_url:
        await process_click(short_code, request, background_tasks)
        return RedirectResponse(url=cached_url, status_code=307)
    
    # 2. Check Database
    result = await db.execute(select(URL).where(URL.short_code == short_code))
    url = result.scalar_one_or_none()
    
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
        
    if url.expires_at and url.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="URL expired")
        
    # 3. Cache for future requests
    background_tasks.add_task(set_cached_url, short_code, url.original_url)
    
    # 4. Process event
    await process_click(short_code, request, background_tasks)
    
    return RedirectResponse(url=url.original_url, status_code=307)
