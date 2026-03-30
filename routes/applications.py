from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional
from services.application_manager import create_application, get_applications_by_job, get_applications_by_user, update_status
import uuid, os

router = APIRouter()

@router.post("/")
async def apply(
    job_id: str = Form(...),
    user_id: str = Form(...),
    candidate_name: str = Form(...),
    candidate_email: str = Form(...),
    cover_letter: Optional[str] = Form(""),
    resume: Optional[UploadFile] = File(None)
):
    resume_path = None
    if resume:
        os.makedirs("/data/resumes", exist_ok=True)
        filename = f"{uuid.uuid4()}_{resume.filename}"
        resume_path = f"/data/resumes/{filename}"
        with open(resume_path, "wb") as f:
            f.write(await resume.read())

    app = create_application({
        "job_id": job_id,
        "user_id": user_id,
        "candidate_name": candidate_name,
        "candidate_email": candidate_email,
        "cover_letter": cover_letter,
        "resume_path": resume_path
    })
    return app

@router.get("/job/{job_id}")
async def apps_for_job(job_id: str):
    return get_applications_by_job(job_id)

@router.get("/user/{user_id}")
async def apps_for_user(user_id: str):
    return get_applications_by_user(user_id)

@router.patch("/{app_id}/status")
async def change_status(app_id: str, status: str):
    return update_status(app_id, status)