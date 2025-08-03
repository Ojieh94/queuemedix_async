from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from app.oauth2 import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession
from app import schemas, models
from app.crud import department as dpt_crud
from app.database import get_async_db

router = APIRouter(
    tags=['Departments']
)

"""
create department
list all available department
list department by id
update department
delete department
"""

@router.post('/departments/add', status_code=status.HTTP_201_CREATED, response_model=schemas.Department)
async def add_department(payload: schemas.DepartmentCreate, db: AsyncSession = Depends(get_async_db)):
    department = await dpt_crud.create_department(payload, db)
    return department

@router.get('/departments', status_code=status.HTTP_200_OK, response_model=List[schemas.Department])
async def list_departments(skip: int = 0, limit: int = 10, search: Optional[str] = "", db: AsyncSession = Depends(get_async_db)):
    departments = await dpt_crud.list_departments(skip, limit, search, db)
    return departments

@router.get('/departments/{department_id}', status_code=status.HTTP_200_OK, response_model=schemas.Department)
async def get_department(department_id: int, db: AsyncSession = Depends(get_async_db)):
    department = await dpt_crud.get_department_by_id(department_id, db)
    if not department:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    return department

@router.put('/departments/{department_id}', status_code=status.HTTP_202_ACCEPTED, response_model=schemas.Department)
async def update_department(department_id: int, payload: schemas.DepartmentUpdate, db: AsyncSession = Depends(get_async_db)):
    department = await dpt_crud.get_department_by_id(department_id, db)
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Department not found"
        )
    updated_department = await dpt_crud.update_department(department_id, payload, db)
    return updated_department

@router.delete('/departments/{department_id}', status_code=status.HTTP_202_ACCEPTED)
async def delete_department(department_id: int, db: AsyncSession = Depends(get_async_db)):
    department = await dpt_crud.get_department_by_id(department_id, db)
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Department not found"
        )
    await dpt_crud.delete_department(department_id, db)
    return {"message": "Department deleted successfully!"}
