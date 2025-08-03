from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app import models, schemas

async def get_admin(db: AsyncSession, admin_id: int):
    result = await db.execute(select(models.Admin).filter(models.Admin.id == admin_id))
    return result.scalars().first()

async def get_admins(db: AsyncSession, offset: int = 0, limit: int = 10):
    result = await db.execute(
        select(models.Admin).offset(offset).limit(limit)
    )
    return result.scalars().all()

async def get_admin_by_email(db: AsyncSession, email: str):
    stmt = (
        select(models.Admin)
        .join(models.User, models.Admin.user_id == models.User.id)
        .filter(models.User.email == email)
    )
    result = await db.execute(stmt)
    return result.scalars().first()

async def get_admin_by_user_id(db: AsyncSession, user_id: int):
    result = await db.execute(
        select(models.Admin).filter(models.Admin.user_id == user_id)
    )
    return result.scalars().first()

async def update_admin(db: AsyncSession, admin_id: int, admin_payload: schemas.AdminUpdate) -> models.Admin:
    admin = await get_admin(db=db, admin_id=admin_id)
    if not admin:
        return None

    admin_update = admin_payload.model_dump(exclude_unset=True)
    for k, v in admin_update.items():
        setattr(admin, k, v)

    await db.commit()
    await db.refresh(admin)
    return admin

async def delete_admin(db: AsyncSession, admin_id: int):
    admin = await get_admin(db, admin_id)
    if not admin:
        return False

    await db.delete(admin)
    await db.commit()
    return True
