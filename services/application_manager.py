import json, os, uuid
from datetime import datetime

APPS_FILE = "data/applications.json"

def _load():
    if not os.path.exists(APPS_FILE):
        return []
    with open(APPS_FILE, "r") as f:
        return json.load(f)

def _save(apps):
    os.makedirs("data", exist_ok=True)
    with open(APPS_FILE, "w") as f:
        json.dump(apps, f, indent=2)

def create_application(data):
    apps = _load()
    app = {**data, "id": str(uuid.uuid4()), "status": "pending", "applied_at": datetime.now().isoformat()}
    apps.append(app)
    _save(apps)
    return app

def get_applications_by_job(job_id):
    return [a for a in _load() if a["job_id"] == job_id]

def get_applications_by_user(user_id):
    return [a for a in _load() if a["user_id"] == user_id]

def update_status(app_id, status):
    apps = _load()
    for a in apps:
        if a["id"] == app_id:
            a["status"] = status
            break
    _save(apps)
    return next((a for a in apps if a["id"] == app_id), None)