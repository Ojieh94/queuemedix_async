from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app import schemas
from app.crud import patients as pat_crud, appointment as apt_crud, hospitals as hp_crud, doctors as doc_crud
from app.database import get_db

router = APIRouter(
    tags=['Appointments']
)

@router.put('/appointments/{appointment_id}/assign_doctor', status_code=status.HTTP_202_ACCEPTED)
async def assign_doctor(appointment_id: int, payload: schemas.AssignDoctor, db: AsyncSession = Depends(get_db)):
    appointment = await apt_crud.get_appointment_by_id(appointment_id, db)
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    
    doctor = await doc_crud.get_doctor(db, payload.doctor_id)
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    
    if not doctor.is_available:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Doctor has already been assigned")
    
    appointment.doctor_id = payload.doctor_id
    await db.commit()
    await db.refresh(appointment)

    doctor.is_available = False
    await db.commit()
    await db.refresh(doctor)

    return {"message": "doctor assigned successfully!"}


@router.post('/appointments/new_appointment', status_code=status.HTTP_201_CREATED)
async def create_appointment(patient_id: int, apt_payload: schemas.AppointmentCreate, db: AsyncSession = Depends(get_db)):
    patient = await pat_crud.get_patient_by_id(patient_id, db)
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    
    if apt_payload.scheduled_time < datetime.now(timezone.utc): 
        raise HTTPException(
            status_code=400, detail="Appointment date cannot be in the past.")

    time_is_taken = await apt_crud.get_hospital_appointment_by_schedule_time(
        apt_payload.hospital_id, apt_payload.scheduled_time, db)
    if time_is_taken:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Time slot is already taken")

    existing_appointment = await apt_crud.get_patient_pending_appointments(
        patient_id, db)
    if existing_appointment:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Patient already has a pending appointment")

    hospital = await hp_crud.get_hospital_id(apt_payload.hospital_id, db)
    if not hospital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")

    await apt_crud.create_appointment(patient_id, apt_payload, db)

    return {"message": "Appointment created successfully!"}


@router.get('/appointments', status_code=status.HTTP_200_OK, response_model=List[schemas.Appointment])
async def get_appointments(skip: int = 0, limit: int = 10, db: AsyncSession = Depends(get_db)):
    appointments = await apt_crud.get_appointments(skip, limit, db)
    return appointments

@router.get('/appointments/patient/{patient_id}', status_code=status.HTTP_200_OK, response_model=List[schemas.Appointment])
async def get_patient_appointments(patient_id: int, skip: int = 0, limit: int = 10, db: AsyncSession = Depends(get_db)):
    patient = await pat_crud.get_patient_by_id(patient_id, db)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    appointments = await apt_crud.get_patient_appointments(patient_id, skip, limit, db)
    return appointments

@router.get('/appointments/hospital/{hospital_id}', status_code=status.HTTP_200_OK, response_model=List[schemas.Appointment])
async def get_hospital_appointment(hospital_id: int, skip: int = 0, limit: int = 10, db: AsyncSession = Depends(get_db)):
    hospital = await hp_crud.get_hospital_id(hospital_id, db)
    if not hospital:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")
    appointments = await apt_crud.get_appointment_by_hospital_id(hospital_id, skip, limit, db)
    return appointments

@router.get('/appointments/doctor/{doctor_id}', status_code=status.HTTP_200_OK, response_model=List[schemas.Appointment])
async def get_doctor_appointment(doctor_id: int, skip: int = 0, limit: int = 10, db: AsyncSession = Depends(get_db)):
    doctor = await doc_crud.get_doctor(db=db, doctor_id=doctor_id)
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    appointments = await apt_crud.get_appointment_by_doctor_id(
        doctor_id, skip, limit, db)
    return appointments

@router.get('/appointments/uncompleted', status_code=status.HTTP_200_OK, response_model=List[schemas.Appointment])
async def get_uncompleted_appointments(db: AsyncSession = Depends(get_db)):
    appointments = await apt_crud.get_uncompleted_appointments(db)
    return appointments

@router.get('/appointments/pending_appointments', status_code=status.HTTP_200_OK, response_model=List[schemas.Appointment])
async def get_pending_appointments(db: AsyncSession = Depends(get_db)):
    appointments = await apt_crud.get_pending_appointments(db)
    return appointments

@router.get('/appointments/{appointment_id}', status_code=status.HTTP_200_OK, response_model=schemas.Appointment)
async def get_appointment_by_id(appointment_id: int, db: AsyncSession = Depends(get_db)):
    appointment = await apt_crud.get_appointment_by_id(appointment_id, db)
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    return appointment

@router.delete('/appointments/{appointment_id}/cancel', status_code=status.HTTP_202_ACCEPTED)
async def cancel_appointment(appointment_id: int, db: AsyncSession = Depends(get_db)):
    appointment = await apt_crud.get_appointment_by_id(appointment_id, db)
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    if appointment.status == schemas.AppointmentStatus.CANCELED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Appointment is already canceled")
    await apt_crud.cancel_appointment(appointment_id, db)
    await db.commit()
    doctor = await doc_crud.get_doctor(db=db, doctor_id=appointment.doctor_id)
    doctor.is_available = True
    await db.commit()
    await db.refresh(doctor)
    return {"message": "Appointment has been cancelled successfully!"}

@router.put('/appointments/{appointment_id}/appointment_status', status_code=status.HTTP_202_ACCEPTED)
async def update_appointment_status(appointment_id: int, new_status: schemas.AppointmentStatusUpdate, db: AsyncSession = Depends(get_db)):
    appointment = await apt_crud.get_appointment_by_id(appointment_id, db)
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    await apt_crud.switch_appointment_status(appointment_id, new_status, db)
    await db.commit()
    return {"message": f"Appointment status has been updated to {new_status.status}"}

@router.delete('/appointments/{appointment_id}/delete', status_code=status.HTTP_202_ACCEPTED)
async def delete_db_appointment(appointment_id: int, db: AsyncSession = Depends(get_db)):
    appointment = await apt_crud.get_appointment_by_id(appointment_id, db)
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    await apt_crud.delete_appointment(appointment_id, db)
    await db.commit()
    return {"message": "Appointment has been deleted successfully!"}
