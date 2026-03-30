from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.user_manager import create_user, find_user, get_user_by_id
import uuid

router = APIRouter()

class SignupData(BaseModel):
    name: str
    email: str
    password: str
    type: str  # 'candidate' or 'company'

class LoginData(BaseModel):
    email: str
    password: str
    type: str

@router.post("/signup")
async def signup(data: SignupData):
    existing = find_user(data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = create_user(data.name, data.email, data.password, data.type)
    user.pop("password", None)
    return {"message": "Account created", "user": user}

@router.post("/login")
async def login(data: LoginData):
    user = find_user(data.email)
    if not user or user["password"] != data.password or user["type"] != data.type:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    user = dict(user)
    user.pop("password", None)
    return {"message": "Login successful", "user": user}

@router.get("/user/{user_id}")
async def get_user(user_id: str):
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user = dict(user)
    user.pop("password", None)
    return user