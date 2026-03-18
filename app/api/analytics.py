from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, cast, Date

from app.db.session import get_db
from app.db.models import URL, ClickEvent
from app.api.auth import get_current_user
from app.schemas import AnalyticsResponse
from app.db.models import User

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/{short_code}", response_model=AnalyticsResponse)
async def get_analytics(
    short_code: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(URL).where(URL.short_code == short_code, URL.user_id == current_user.id))
    url = result.scalar_one_or_none()
    
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
        
    referrers_query = (
        select(ClickEvent.referrer, func.count(ClickEvent.id).label('count'))
        .where(ClickEvent.url_id == url.id)
        .group_by(ClickEvent.referrer)
        .order_by(func.count(ClickEvent.id).desc())
        .limit(10)
    )
    referrers_result = await db.execute(referrers_query)
    top_referrers = [{"referrer": row.referrer or "Direct", "count": row.count} for row in referrers_result]
    
    daily_query = (
        select(cast(ClickEvent.timestamp, Date).label('date'), func.count(ClickEvent.id).label('count'))
        .where(ClickEvent.url_id == url.id)
        .group_by(cast(ClickEvent.timestamp, Date))
        .order_by(cast(ClickEvent.timestamp, Date).desc())
        .limit(30)
    )
    daily_result = await db.execute(daily_query)
    clicks_per_day = [{"date": str(row.date), "count": row.count} for row in daily_result]
    
    return AnalyticsResponse(
        url_id=url.id,
        short_code=url.short_code,
        total_clicks=url.click_count,
        top_referrers=top_referrers,
        clicks_per_day=clicks_per_day
    )
