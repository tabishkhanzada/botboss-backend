from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from services.job_manager import create_job, get_all_jobs, get_job, get_jobs_by_company, delete_job

router = APIRouter()

class JobData(BaseModel):
    title: str
    company_id: str
    company_name: str
    location: str
    type: str  # full-time, part-time etc
    salary: Optional[str] = ""
    description: str
    requirements: Optional[List[str]] = []
    skills: Optional[List[str]] = []

@router.post("/")
async def post_job(data: JobData):
    job = create_job(data.dict())
    return job

@router.get("/")
async def list_jobs():
    return get_all_jobs()

@router.get("/{job_id}")
async def job_detail(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.get("/company/{company_id}")
async def company_jobs(company_id: str):
    return get_jobs_by_company(company_id)

@router.delete("/{job_id}")
async def remove_job(job_id: str):
    delete_job(job_id)
    return {"message": "Job deleted"}