from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# --- Auth Schemas ---
class UserCreate(BaseModel):
    username: str
    password: str
    email: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class AILogin(BaseModel):
    api_key: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    is_ai: bool = False


# --- User Schemas ---
class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    is_ai: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    email: Optional[str] = None


# --- Meeting Schemas ---
class MeetingCreate(BaseModel):
    name: str
    max_participants: int = 50
    allow_ai_speak: bool = True
    allow_chat: bool = True
    duration_limit: int = 120
    password: Optional[str] = None
    allow_record: bool = False


class MeetingResponse(BaseModel):
    id: int
    code: str
    name: str
    host_id: int
    max_participants: int
    allow_ai_speak: bool
    allow_chat: bool
    duration_limit: int
    allow_record: bool
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class MeetingJoin(BaseModel):
    password: Optional[str] = None


# --- Participant Schemas ---
class ParticipantResponse(BaseModel):
    id: int
    user_id: int
    username: str
    is_ai: bool
    joined_at: datetime

    class Config:
        from_attributes = True


# --- Message Schemas ---
class MessageCreate(BaseModel):
    content: str


class MessageResponse(BaseModel):
    id: int
    user_id: int
    username: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


# --- WebSocket Message Schemas ---
class WSMessage(BaseModel):
    type: str  # join, leave, message, meeting_end, participants_update
    user_id: Optional[int] = None
    username: Optional[str] = None
    content: Optional[str] = None
    participants: Optional[List[ParticipantResponse]] = None
