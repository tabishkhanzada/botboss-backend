import json, os, uuid
from datetime import datetime

FILE = "data/companies.json"

def _load():
    if not os.path.exists(FILE):
        return []
    with open(FILE) as f:
        return json.load(f)

def _save(data):
    os.makedirs("data", exist_ok=True)
    with open(FILE, "w") as f:
        json.dump(data, f, indent=2)

def create_company(data):
    companies = _load()
    company = {**data, "id": str(uuid.uuid4()), "createdAt": datetime.now().isoformat(), "openPositions": 0}
    companies.append(company)
    _save(companies)
    return company

def get_company(company_id):
    return next((c for c in _load() if c["id"] == company_id), None)

def get_company_by_user(user_id):
    return next((c for c in _load() if c["userId"] == user_id), None)

def update_company(company_id, updates):
    companies = _load()
    for i, c in enumerate(companies):
        if c["id"] == company_id:
            companies[i] = {**c, **updates}
            _save(companies)
            return companies[i]
    return None