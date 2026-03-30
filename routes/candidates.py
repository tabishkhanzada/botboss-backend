from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from services.candidate_manager import create_candidate, get_candidate_by_user, update_candidate

router = APIRouter()

class CandidateData(BaseModel):
    userId: str
    name: str
    email: str
    role: Optional[str] = ""
    experience: Optional[str] = ""
    location: Optional[str] = ""
    skills: Optional[List[str]] = []
    availability: Optional[str] = ""
    expectedSalary: Optional[str] = ""
    avatar: Optional[str] = ""

@router.post("/")
async def create(data: CandidateData):
    return create_candidate(data.dict())

@router.get("/user/{user_id}")
async def by_user(user_id: str):
    c = get_candidate_by_user(user_id)
    if not c:
        raise HTTPException(status_code=404, detail="Not found")
    return c

@router.patch("/{candidate_id}")
async def update(candidate_id: str, data: dict):
    return update_candidate(candidate_id, data)