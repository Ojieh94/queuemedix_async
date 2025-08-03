import os
import redis.asyncio as redis
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, Depends, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from contextlib import asynccontextmanager
from datetime import datetime

# Import database and models
from app.database import async_engine, Base, get_async_db
from app.models import Message
from app.websocket_manager import manager
from tasks import send_notification

# Import routers
from app.routers import (
    admins, auth, hospitals, medical_records, queue_sys, users, doctors,
    sign_up_link as link_gen, email_validation, department, appointment, patients, password_reset, message
)
from app.crud import sign_up_link as link
from app.crud import password_reset as reset_token

# Import middleware
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

# Function to schedule the cleanup task
async def cleanup_job():
    async with get_async_db() as db:
        try:
            await link.delete_expired_tokens(db)
            await reset_token.delete_expired_tokens(db)
        except Exception as e:
            print(f"Error deleting tokens from database: {e}")

# Start the scheduler
def start_scheduler():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(func=cleanup_job, trigger="interval", hours=24)
    scheduler.start()
    return scheduler

# Use asynccontextmanager for lifespan management
@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = start_scheduler()
    yield
    scheduler.shutdown()

# Initialize the FastAPI application
app = FastAPI(lifespan=lifespan)

# Add origins
origins = [
    "http://localhost",
    "https://queue-medix.vercel.app",
    "https://www.queuemedix.com",
    "https://queuemedix.com",
]

# CORS Middleware setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"http://localhost:\d+",  # covers localhost with any port
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# Read Redis credentials from environment variables
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

@app.get("/redis-test")
async def test_redis():
    await redis_client.set("message", "Hello from Redis!")
    msg = await redis_client.get("message")
    return {"redis_message": msg}

# WebSocket for chat functionality
@app.websocket("/chat/{sender_id}/{receiver_id}")
async def chat_endpoint(websocket: WebSocket, sender_id: int, receiver_id: int, db: AsyncSession = Depends(get_async_db)):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()

            # Store message in database
            message = Message(sender_id=sender_id, receiver_id=receiver_id,
                              message_text=data, timestamp=datetime.now())
            db.add(message)
            await db.commit()

            # Send the message to all connected clients
            await manager.send_message(f"User {sender_id}: {data}")

            # Trigger notification in the background
            send_notification.delay(receiver_id, data)
    except WebSocketDisconnect:
        await manager.disconnect(websocket)

# Database initialization using lifespan event handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    scheduler = start_scheduler()
    yield
    scheduler.shutdown()

# Include routers
app.include_router(message.router)
app.include_router(password_reset.router)
app.include_router(email_validation.router)
app.include_router(link_gen.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(hospitals.router)
app.include_router(doctors.router)
app.include_router(patients.router)
app.include_router(department.router)
app.include_router(appointment.router)
app.include_router(admins.router)
app.include_router(medical_records.router)
app.include_router(queue_sys.router)

@app.get('/')
async def root():
    return {'message': 'Queue_Medix API!'}
