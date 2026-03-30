import json, os, uuid
from datetime import datetime

FILE = "data/candidates.json"

def _load():
    if not os.path.exists(FILE):
        return []
    with open(FILE) as f:
        return json.load(f)

def _save(data):
    os.makedirs("data", exist_ok=True)
    with open(FILE, "w") as f:
        json.dump(data, f, indent=2)

def create_candidate(data):
    candidates = _load()
    candidate = {**data, "id": str(uuid.uuid4()), "createdAt": datetime.now().isoformat(), "appliedJobs": []}
    candidates.append(candidate)
    _save(candidates)
    return candidate

def get_candidate_by_user(user_id):
    return next((c for c in _load() if c["userId"] == user_id), None)

def update_candidate(candidate_id, updates):
    candidates = _load()
    for i, c in enumerate(candidates):
        if c["id"] == candidate_id:
            candidates[i] = {**c, **updates}
            _save(candidates)
            return candidates[i]
    return None