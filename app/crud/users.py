from typing import List, Optional
from fastapi import Depends, HTTPException
from sqlalchemy import or_, select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app import models, schemas
from app.crud.hospitals import get_hospital_by_email

async def get_user_by_email(db: AsyncSession, email: str) -> Optional[models.User]:
    result = await db.execute(select(models.User).where(models.User.email == email))
    return result.scalars().first()

async def get_users(db: AsyncSession, offset: int = 0, limit: int = 10, search: Optional[str] = "") -> List[models.User]:
    stmt = select(models.User)
    if search:
        stmt = stmt.where(
            or_(
                models.User.name.contains(search),
                models.User.state.contains(search)
            )
        )
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_user(db: AsyncSession, user_id: int) -> Optional[models.User]:
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    return result.scalars().first()

async def delete_user(db: AsyncSession, user_id: int):
    user = await get_user(db=db, user_id=user_id)
    if not user:
        return False
    await db.delete(user)
    await db.commit()
    return True

# getting all hospital and user's email address
async def confirm_emails(email: str, db: AsyncSession):
    user_email = await get_user_by_email(db=db, email=email)
    hospital_email = await get_hospital_by_email(db=db, email=email)
    
    if user_email:
        return user_email
    elif hospital_email:
        return hospital_email
    else:
        return None

# Example for password_reset_email (commented out)
# async def password_reset_email(email: str, db: AsyncSession):
#     email_check = await confirm_emails(email, db)
#     result = await db.execute(select(models.PasswordResetToken).where(models.PasswordResetToken.email == email_check))
#     email_obj = result.scalars().first()
#     if not email_obj:
#         return None
#     return email_obj