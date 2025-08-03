from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models import Message
from app.database import get_async_db

router = APIRouter(
    tags=["Message Bot"]
)

@router.get("/chat/history/{user_id}/{other_user_id}")
async def get_chat_history(user_id: int, other_user_id: int, db: AsyncSession = Depends(get_async_db)):
    stmt = select(Message).where(
        ((Message.sender_id == user_id) & (Message.receiver_id == other_user_id)) |
        ((Message.sender_id == other_user_id) & (Message.receiver_id == user_id))
    ).order_by(Message.timestamp)
    result = await db.execute(stmt)
    messages = result.scalars().all()
    return messages
