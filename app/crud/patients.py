from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.sql import or_
from typing import Optional, List
from app import models, schemas

"""
list all patient
list patient by id and hospital_card_number
update patient
delete patient
"""

async def get_patient_by_user_id(db: AsyncSession, user_id: int) -> Optional[models.Patient]:
    result = await db.execute(
        select(models.Patient).join(models.User).filter(models.Patient.user_id == user_id)
    )
    return result.scalars().first()

async def get_patient_by_email(db: AsyncSession, email: str) -> Optional[models.Patient]:
    result = await db.execute(
        select(models.Patient)
        .join(models.User, models.Patient.user_id == models.User.id)
        .filter(models.User.email == email)
    )
    return result.scalars().first()

async def get_patients(skip: int, limit: int, search: Optional[str], db: AsyncSession) -> List[models.Patient]:
    stmt = select(models.Patient).join(models.User, models.Patient.user_id == models.User.id)
    if search:
        stmt = stmt.filter(
            or_(
                models.User.last_name.contains(search),
                models.Patient.hospital_card_id.contains(search)
            )
        )
    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_patient_by_id(patient_id: int, db: AsyncSession) -> Optional[models.Patient]:
    result = await db.execute(
        select(models.Patient).filter(models.Patient.id == patient_id)
    )
    return result.scalars().first()

async def get_patient_by_card_id(hospital_card_id: str, db: AsyncSession) -> Optional[models.Patient]:
    result = await db.execute(
        select(models.Patient).filter(models.Patient.hospital_card_id == hospital_card_id)
    )
    return result.scalars().first()

async def update_patient(patient_id: int, patient_payload: schemas.PatientUpdate, db: AsyncSession) -> Optional[models.Patient]:
    patient = await get_patient_by_id(patient_id, db)
    if not patient:
        return False

    patient_update = patient_payload.model_dump(exclude_unset=True)
    for k, v in patient_update.items():
        setattr(patient, k, v)

    await db.commit()
    await db.refresh(patient)
    return patient

async def delete_patient(patient_id: int, db: AsyncSession):
    patient = await get_patient_by_id(patient_id, db)
    if not patient:
        return False

    await db.delete(patient)
    await db.commit()
