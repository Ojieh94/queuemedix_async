import secrets
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models import SignupLink

async def create_signup_link(email: str, db: AsyncSession) -> str:
    token = secrets.token_urlsafe(32)
    signup_link = SignupLink(token=token, email=email)
    db.add(signup_link)
    await db.commit()
    return token

# background task for periodic cleanup
async def delete_expired_tokens(db: AsyncSession):
    expired_time = datetime.now() - timedelta(hours=24)
    await db.execute(
        SignupLink.__table__.delete().where(SignupLink.created_at < expired_time)
    )
    await db.commit()