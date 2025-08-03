from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app import models, schemas


async def create_record(db: AsyncSession, payload: schemas.MedicalRecordCreate) -> models.MedicalRecord:
    medical_record = models.MedicalRecord(**payload.model_dump())
    db.add(medical_record)
    await db.commit()
    await db.refresh(medical_record)
    return medical_record


async def get_record(db: AsyncSession, record_id: int) -> models.MedicalRecord:
    result = await db.execute(
        select(models.MedicalRecord).where(models.MedicalRecord.id == record_id)
    )
    return result.scalars().first()


async def get_patient_record(db: AsyncSession, patient_id: int) -> models.MedicalRecord:
    result = await db.execute(
        select(models.MedicalRecord).where(models.MedicalRecord.patient_id == patient_id)
    )
    return result.scalars().first()


async def update_record(db: AsyncSession, record_id: int, record_payload: schemas.MedicalRecordUpdate) -> models.MedicalRecord:
    record = await get_record(db=db, record_id=record_id)
    if not record:
        return None

    record_update = record_payload.model_dump(exclude_unset=True)
    for k, v in record_update.items():
        setattr(record, k, v)

    await db.commit()
    await db.refresh(record)
    return record


async def delete_record(db: AsyncSession, record_id: int):
    record = await get_record(db, record_id=record_id)
    if not record:
        return None

    await db.delete(record)
    await db.commit()