from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Literal




# -------------------------- User ----------------------
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    email: EmailStr
    password: str



# -------------------------- Post ----------------------
class PostCreate(BaseModel):
    title: str
    content: str
    published: bool


class PostUpdate(BaseModel):
    title: str
    content: str
    published: bool


class PostResponse(BaseModel):
    title: str
    content: str
    created_at: datetime
    owner_id: int

    owner: UserResponse

    class Config:
        from_attributes = True


class PostVoteResponse(BaseModel):
    Post: PostResponse
    votes: int

    class Config:
        from_attributes = True


# -------------------------- Token ----------------------
class Token(BaseModel):
    access_token: str
    token_type: str


# -------------------------- Vote ----------------------
class Vote(BaseModel):
    post_id: int
    dir: Literal[0, 1]