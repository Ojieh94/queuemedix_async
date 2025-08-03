from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from app.oauth2 import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession
from app import schemas
from app.crud import doctors as doctor_crud, admins as admin_crud, hospitals as hos_crud
from app.database import get_async_db

router = APIRouter(
    tags=['Doctors']
)

@router.get('/doctors', status_code=200, response_model=List[schemas.DoctorResponse])
async def get_all_doctors(
    db: AsyncSession = Depends(get_async_db),
    name: str = None,
    specialization: str = None,
    offset: int = 0,
    limit: int = 10
):
    doctors = await doctor_crud.get_doctors(db=db, name=name, specialization=specialization, offset=offset, limit=limit)
    return doctors

@router.get('/doctors/{doctor_id}', status_code=200, response_model=schemas.DoctorResponse)
async def get_doctor_by_id(doctor_id: int, db: AsyncSession = Depends(get_async_db)):
    doctor = await doctor_crud.get_doctor(db=db, doctor_id=doctor_id)
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    return doctor

@router.get('/doctors/availability/{hospital_id}', status_code=200, response_model=List[schemas.DoctorResponse])
async def get_available_doctors(
    hospital_id: int,
    db: AsyncSession = Depends(get_async_db),
    offset: int = 0,
    limit: int = 10
):
    hospital = await hos_crud.get_hospital_id(hospital_id, db)
    if not hospital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")
    doctors = await doctor_crud.get_available_doctors(db=db, hospital_id=hospital_id, offset=offset, limit=limit)
    return doctors

@router.put('/doctors/{doctor_id}', status_code=200, response_model=schemas.DoctorResponse)
async def update_doctor(
    doctor_id: int,
    doctor_payload: schemas.DoctorUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: schemas.Doctor = Depends(get_current_user)
):
    db_doctor = await doctor_crud.get_doctor(db=db, doctor_id=doctor_id)
    if not db_doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    if current_user.id != doctor_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="You cannot perform this action")
    doctor = await doctor_crud.update_doctor(db=db, doctor_id=doctor_id, doctor_payload=doctor_payload)
    return doctor

@router.delete('/doctors/{doctor_id}', status_code=200)
async def delete_doctor(
    doctor_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: schemas.User = Depends(get_current_user)
):
    doctor = await doctor_crud.get_doctor(db=db, doctor_id=doctor_id)
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")

    # Authorization checks
    if current_user.role == schemas.UserRole.PATIENT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Patients are not allowed to delete doctors.")

    if current_user.role == schemas.UserRole.DOCTOR:
        current_doctor = await doctor_crud.get_doctor_by_user_id(
            db=db, user_id=current_user.id)
        if current_doctor.id != doctor_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="Doctors can only delete their own records.")

    if current_user.role == schemas.UserRole.ADMIN:
        current_admin = await admin_crud.get_admin_by_user_id(
            db=db, user_id=current_user.id)
        if current_admin.admin_type != schemas.AdminType.SUPER_ADMIN:
            if current_admin.hospital_id != doctor.hospital_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not authorized to delete this doctor."
                )

    # Delete the doctor
    await doctor_crud.delete_doctor(db=db, doctor_id=doctor_id)

    return {"message": "Doctor deleted successfully"}
