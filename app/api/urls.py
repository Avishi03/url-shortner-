from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
from datetime import datetime

from app.db.session import get_db
from app.db.models import URL, User
from app.schemas import URLCreate, URLResponse
from app.api.auth import get_current_user
from app.services.url_service import encode_base62

router = APIRouter(prefix="/urls", tags=["urls"])

@router.post("", response_model=URLResponse)
async def create_url(
    url_in: URLCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_url = URL(
        original_url=url_in.original_url, 
        user_id=current_user.id, 
        short_code="temp"
    )
    db.add(db_url)
    await db.flush()
    
    db_url.short_code = encode_base62(db_url.id)
    await db.commit()
    await db.refresh(db_url)
    return db_url

@router.get("", response_model=List[URLResponse])
async def list_urls(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(URL).where(URL.user_id == current_user.id))
    return result.scalars().all()

@router.delete("/{short_code}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_url(
    short_code: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(URL).where(URL.short_code == short_code, URL.user_id == current_user.id))
    url = result.scalar_one_or_none()
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    
    await db.delete(url)
    await db.commit()
