import json, os, uuid
from datetime import datetime

JOBS_FILE = "data/jobs.json"

def _load():
    if not os.path.exists(JOBS_FILE):
        return []
    with open(JOBS_FILE, "r") as f:
        return json.load(f)

def _save(jobs):
    os.makedirs("data", exist_ok=True)
    with open(JOBS_FILE, "w") as f:
        json.dump(jobs, f, indent=2)

def create_job(data):
    jobs = _load()
    job = {**data, "id": str(uuid.uuid4()), "posted_at": datetime.now().isoformat(), "status": "active"}
    jobs.append(job)
    _save(jobs)
    return job

def get_all_jobs():
    return _load()

def get_job(job_id):
    return next((j for j in _load() if j["id"] == job_id), None)

def get_jobs_by_company(company_id):
    return [j for j in _load() if j["company_id"] == company_id]

def delete_job(job_id):
    jobs = [j for j in _load() if j["id"] != job_id]
    _save(jobs)