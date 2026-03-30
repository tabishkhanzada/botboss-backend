from pymongo import MongoClient
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import interview, auth, jobs, applications, companies, candidates
import os
app = FastAPI(debug=True)
app = FastAPI()
from dotenv import load_dotenv
load_dotenv()
MONGO_URL = os.getenv("MONGODB_URL")
client = MongoClient(MONGO_URL)
db = client.get_database("botboss")  

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=[
#         "http://localhost:3000",
#         "https://botboss.vercel.app",
#         "https://*.vercel.app"
#     ],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(interview.router, prefix="/interview", tags=["Interview"])
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
app.include_router(applications.router, prefix="/applications", tags=["Applications"])
app.include_router(companies.router, prefix="/companies", tags=["Companies"])
app.include_router(candidates.router, prefix="/candidates", tags=["Candidates"])

@app.on_event("startup")
async def startup_event():
    dirs = [
        "data/sessions", "data/reports",
        "data/temp_audio", "data/users",
        "data/resumes"
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)

@app.get("/")
def read_root():
    return {"message": "Welcome to BotBoss!", "status": "active", "version": "1.0.0"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}