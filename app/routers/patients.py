from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from app.oauth2 import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession
from app import schemas, models
from app.crud import patients as patient_crud
from app.database import get_async_db

router = APIRouter(
    tags=['Patients']
)

"""
list all patient
list patient by id and hospital_card_number
update patient
delete patient
"""

@router.get("/patients", status_code=status.HTTP_200_OK, response_model=List[schemas.PatientResponse])
async def get_all_patients(skip: int = 0, limit: int = 10, search: Optional[str] = "", db: AsyncSession = Depends(get_async_db)):
    patients = await patient_crud.get_patients(skip, limit, search, db)
    return patients

@router.get('/patients/{patient_id}', status_code=status.HTTP_200_OK, response_model=schemas.PatientResponse)
async def get_single_patient(patient_id: int, db: AsyncSession = Depends(get_async_db)):
    patient = await patient_crud.get_patient_by_id(patient_id, db)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return patient

@router.get('/patients/cards/{patient_card_id}', status_code=status.HTTP_200_OK, response_model=schemas.PatientResponse)
async def fetch_patient(patient_card_id: str, db: AsyncSession = Depends(get_async_db), current_user: models.User = Depends(get_current_user)):
    patient = await patient_crud.get_patient_by_card_id(patient_card_id, db)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    allowed_admins = {schemas.UserRole.ADMIN, schemas.UserRole.DOCTOR}
    if current_user.role not in allowed_admins and current_user.id != patient.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized! Aborting..."
        )
    return patient

@router.put('/patients/{patient_id}', status_code=status.HTTP_202_ACCEPTED, response_model=schemas.PatientResponse)
async def update_patient(
    patient_id: int,
    patient_payload: schemas.PatientUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: models.User = Depends(get_current_user),
    admin_user: models.Admin = Depends(get_current_user)
):
    patient = await patient_crud.get_patient_by_id(patient_id, db)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    allowed_admins = {schemas.AdminType.SUPER_ADMIN, schemas.AdminType.HOSPITAL_ADMIN}
    if admin_user.admin_type not in allowed_admins and current_user.id != patient.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized! Aborting..."
        )
    updated_patient = await patient_crud.update_patient(patient_id, patient_payload, db)
    return updated_patient

@router.delete('/patients/{patient_id}', status_code=status.HTTP_202_ACCEPTED)
async def delete_patient(
    patient_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: models.User = Depends(get_current_user),
    admin_users: models.Admin = Depends(get_current_user)
):
    patient = await patient_crud.get_patient_by_id(patient_id, db)
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found"
        )
    allowed_admins = {schemas.AdminType.SUPER_ADMIN, schemas.AdminType.HOSPITAL_ADMIN}
    if admin_users.admin_type not in allowed_admins and current_user.id != patient.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized! Aborting..."
        )
    await patient_crud.delete_patient(patient_id, db)
    return {"message": "Patient deleted successfully!"}

# @router.delete('/patients/backend/{patient_id}', status_code=status.HTTP_202_ACCEPTED)
# async def delete_patient(patient_id: int, db: AsyncSession = Depends(get_async_db)):
#     patient = await patient_crud.get_patient_by_id(patient_id, db)
#     if not patient:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found"
#         )
#     await patient_crud.delete_patient(patient_id, db)
#     return {"message": "Patient deleted successfully!"}
