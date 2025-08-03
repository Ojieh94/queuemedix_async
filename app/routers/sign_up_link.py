from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_async_db
from app.crud import sign_up_link as link_gen

router = APIRouter(
    tags=["Unique Signup Link Generator"]
)

@router.post("/generate-signup-link/")
async def generate_link(email: str, db: AsyncSession = Depends(get_async_db)):
    token = await link_gen.create_signup_link(email, db)
    return {"signup_token": token}
