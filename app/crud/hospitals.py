from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_
from typing import Optional, List
from app import models, schemas

"""
create hospital
list hospitals
get a single hospital by name
update hospital details
delete/remove hospital
"""

async def create_hospital(payload: schemas.HospitalCreate, db: AsyncSession) -> models.Hospital:
    hospital = models.Hospital(**payload.model_dump())
    db.add(hospital)
    await db.commit()
    await db.refresh(hospital)
    return hospital

async def get_hospital_by_email(db: AsyncSession, email: str) -> Optional[models.Hospital]:
    result = await db.execute(select(models.Hospital).filter(models.Hospital.email == email))
    return result.scalars().first()

async def get_hospital_id(hospital_id: int, db: AsyncSession) -> Optional[models.Hospital]:
    result = await db.execute(select(models.Hospital).filter(models.Hospital.id == hospital_id))
    return result.scalars().first()

async def get_hospitals(db: AsyncSession, offset: int = 0, limit: int = 10, search: Optional[str] = "") -> List[models.Hospital]:
    stmt = select(models.Hospital)
    if search:
        stmt = stmt.filter(
            or_(models.Hospital.name.contains(search), models.Hospital.state.contains(search))
        )
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

# get hospital doctors
async def get_hospital_doctors(hospital_id: int, db: AsyncSession):
    result = await db.execute(select(models.Doctor).filter(models.Doctor.hospital_id == hospital_id))
    return result.scalars().all()

# get available doctors 
async def get_hospital_available_doctors(hospital_id: int, db: AsyncSession):
    result = await db.execute(
        select(models.Doctor).filter(
            models.Doctor.hospital_id == hospital_id,
            models.Doctor.is_available == True
        )
    )
    return result.scalars().all()

# get all appointments
async def get_hospital_appointments(hospital_id: int, db: AsyncSession):
    result = await db.execute(select(models.Appointment).filter(models.Appointment.hospital_id == hospital_id))
    return result.scalars().all()

async def get_hospital_by_name(name: str, db: AsyncSession) -> Optional[models.Hospital]:
    result = await db.execute(select(models.Hospital).filter(models.Hospital.name == name))
    return result.scalars().first()

async def update_hospital(hospital_id: int, payload: schemas.HospitalUpdate, db: AsyncSession) -> Optional[models.Hospital]:
    result = await db.execute(select(models.Hospital).filter(models.Hospital.id == hospital_id))
    hospital = result.scalars().first()
    if not hospital:
        return False

    hospital_dict = payload.model_dump(exclude_unset=True)
    for k, v in hospital_dict.items():
        setattr(hospital, k, v)

    await db.commit()
    await db.refresh(hospital)
    return hospital

async def delete_hospital(hospital_id: int, db: AsyncSession):
    result = await db.execute(select(models.Hospital).filter(models.Hospital.id == hospital_id))
    hospital = result.scalars().first()
    if not hospital:
        return False

    await db.delete(hospital)
    await db.commit()