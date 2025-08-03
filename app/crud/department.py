from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional, List
from app import models, schemas

"""
create department
list all available department
list department by id
update department
delete department
"""

async def create_department(payload: schemas.DepartmentCreate, db: AsyncSession) -> models.Department:
    department = models.Department(**payload.model_dump())
    db.add(department)
    await db.commit()
    await db.refresh(department)
    return department

async def list_departments(skip: int, limit: int, search: Optional[str], db: AsyncSession) -> List[models.Department]:
    stmt = select(models.Department)
    if search:
        stmt = stmt.where(models.Department.name.contains(search))
    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_department_by_id(department_id: int, db: AsyncSession) -> Optional[models.Department]:
    stmt = select(models.Department).where(models.Department.id == department_id)
    result = await db.execute(stmt)
    return result.scalars().first()

async def update_department(department_id: int, payload: schemas.DepartmentUpdate, db: AsyncSession) -> Optional[models.Department]:
    department = await get_department_by_id(department_id, db)
    if not department:
        return False

    updated_data = payload.model_dump(exclude_unset=True)
    for k, v in updated_data.items():
        setattr(department, k, v)

    await db.commit()
    await db.refresh(department)
    return department

async def delete_department(department_id: int, db: AsyncSession):
    department = await get_department_by_id(department_id, db)
    if not department:
        return False

    await db.delete(department)
    await db.commit()
