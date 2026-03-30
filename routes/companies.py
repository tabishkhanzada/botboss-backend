from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from services.company_manager import create_company, get_company, get_company_by_user, update_company

router = APIRouter()

class CompanyData(BaseModel):
    userId: str
    name: str
    email: str
    industry: Optional[str] = ""
    location: Optional[str] = ""
    description: Optional[str] = ""
    website: Optional[str] = ""
    founded: Optional[str] = ""
    totalEmployees: Optional[str] = ""
    logo: Optional[str] = ""

@router.post("/")
async def create(data: CompanyData):
    return create_company(data.dict())

@router.get("/{company_id}")
async def get(company_id: str):
    c = get_company(company_id)
    if not c:
        raise HTTPException(status_code=404, detail="Company not found")
    return c

@router.get("/user/{user_id}")
async def by_user(user_id: str):
    c = get_company_by_user(user_id)
    if not c:
        raise HTTPException(status_code=404, detail="Not found")
    return c

@router.patch("/{company_id}")
async def update(company_id: str, data: dict):
    return update_company(company_id, data)