from typing import List, Optional
from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app import models, schemas

async def get_doctors(db: AsyncSession, name: str = None, specialization: str = None, offset: int = 0, limit: int = 10) -> List[models.Doctor]:
    stmt = select(models.Doctor).join(models.User).where(models.User.role == schemas.UserRole.DOCTOR)
    if name:
        stmt = stmt.where(
            or_(
                models.User.first_name.ilike(f"%{name}%"),
                models.User.last_name.ilike(f"%{name}%"),
                (models.User.first_name + "" + models.User.last_name).ilike(f"%{name}%")
            )
        )
    if specialization:
        stmt = stmt.where(models.Doctor.specialization.ilike(f"%{specialization}%"))
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_doctor(db: AsyncSession, doctor_id: int) -> Optional[models.Doctor]:
    stmt = select(models.Doctor).where(models.Doctor.id == doctor_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

async def get_doctor_by_email(db: AsyncSession, email: str) -> Optional[models.Doctor]:
    stmt = select(models.Doctor).join(models.User, models.Doctor.user_id == models.User.id).where(models.User.email == email)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

async def get_available_doctors(db: AsyncSession, hospital_id: int, offset: int = 0, limit: int = 10) -> List[models.Doctor]:
    stmt = select(models.Doctor).where(
        models.Doctor.hospital_id == hospital_id,
        models.Doctor.is_available == True
    ).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

async def change_doctor_availability_status(db: AsyncSession, doctor_id: int) -> Optional[models.Doctor]:
    doctor = await get_doctor(db=db, doctor_id=doctor_id)
    if not doctor:
        return False
    doctor.is_available = not doctor.is_available
    await db.commit()
    await db.refresh(doctor)
    return doctor

async def get_doctors_by_specialization(db: AsyncSession, specialization: str, offset: int = 0, limit: int = 10, search: Optional[str] = "") -> List[models.Doctor]:
    stmt = select(models.Doctor).where(models.Doctor.specialization == specialization)
    if search:
        stmt = stmt.where(models.Doctor.specialization.ilike(f"%{search}%"))
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_doctor_by_user_id(db: AsyncSession, user_id: int) -> Optional[models.Doctor]:
    stmt = select(models.Doctor).join(models.User).where(models.Doctor.user_id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

async def update_doctor(db: AsyncSession, doctor_id: int, doctor_payload: schemas.DoctorUpdate) -> Optional[models.Doctor]:
    doctor = await get_doctor(db=db, doctor_id=doctor_id)
    if not doctor:
        return None
    doctor_update = doctor_payload.model_dump(exclude_unset=True)
    for k, v in doctor_update.items():
        setattr(doctor, k, v)
    await db.commit()
    await db.refresh(doctor)
    return doctor

async def delete_doctor(db: AsyncSession, doctor_id: int):
    doctor = await get_doctor(db, doctor_id)
    if not doctor:
        return False
    await db.delete(doctor)
    await db.commit()
