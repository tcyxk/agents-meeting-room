from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from .database import init_db
from .routers import auth, users, meetings, websocket, ai_agents

app = FastAPI(
    title="AI 会议平台 API",
    description="支持真人主持和 AI 代理参与的在线会议平台",
    version="1.0.0"
)

# CORS settings
origins = os.getenv("CORS_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(meetings.router)
app.include_router(ai_agents.router)
app.include_router(websocket.router)


@app.on_event("startup")
def startup_event():
    # Ensure data directory exists
    os.makedirs("./data", exist_ok=True)
    init_db()


@app.get("/")
def root():
    return {"message": "AI 会议平台 API", "version": "1.0.0"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
