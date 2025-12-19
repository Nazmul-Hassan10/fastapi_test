from fastapi import Depends, APIRouter, status, HTTPException, responses
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .. import database, models, utils, schemas
from ..database import get_db
from ..models import User
from ..schemas import UserCreate, UserResponse

router = APIRouter(
    tags=["Users"]
)

@router.get('/users', response_model= list[UserResponse])
async def users(db: AsyncSession = Depends(get_db)):
    query = select(User)

    result = await db.execute(query)
    users = result.scalars().all();

    return users

@router.post('/users', response_model=UserResponse)
async def create_user(user: UserCreate, db: AsyncSession = Depends(get_db)):
    new_user = models.User(**user.model_dump())
    
    hash_pass = utils.hash(new_user.password)
    new_user.password = hash_pass
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user

@router.get('/users/{id}', response_model=UserResponse)
async def get_user_by_id(id: int, db: AsyncSession = Depends(get_db)):
    query = select(models.User).where(models.User.id == id)

    result = await db.execute(query)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"User with id {id} not found"
        )


    return user

