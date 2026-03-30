import json, os, uuid
from datetime import datetime

USERS_DIR = "data/users"
os.makedirs(USERS_DIR, exist_ok=True)

def _users_file():
    return f"{USERS_DIR}/users.json"

def _load():
    if not os.path.exists(_users_file()):
        return []
    with open(_users_file(), "r") as f:
        return json.load(f)

def _save(users):
    with open(_users_file(), "w") as f:
        json.dump(users, f, indent=2)

def create_user(name, email, password, type):
    users = _load()
    user = {
        "id": str(uuid.uuid4()),
        "name": name,
        "email": email,
        "password": password,
        "type": type,
        "created_at": datetime.now().isoformat()
    }
    users.append(user)
    _save(users)
    return user

def find_user(email):
    return next((u for u in _load() if u["email"] == email), None)

def get_user_by_id(user_id):
    return next((u for u in _load() if u["id"] == user_id), None)