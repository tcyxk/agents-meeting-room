from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import secrets
from datetime import datetime

from ..database import get_db
from ..models import User, Meeting, Participant, Message
from ..schemas import (
    MeetingCreate, MeetingResponse, MeetingJoin,
    ParticipantResponse, MessageResponse, MessageCreate
)
from .auth import get_current_user
from .websocket import manager

router = APIRouter(prefix="/api/meetings", tags=["meetings"])


def generate_meeting_code() -> str:
    return secrets.token_hex(4).upper()


@router.post("", response_model=MeetingResponse)
def create_meeting(
    meeting_data: MeetingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    meeting = Meeting(
        code=generate_meeting_code(),
        name=meeting_data.name,
        host_id=current_user.id,
        max_participants=meeting_data.max_participants,
        allow_ai_speak=meeting_data.allow_ai_speak,
        allow_chat=meeting_data.allow_chat,
        duration_limit=meeting_data.duration_limit,
        password=meeting_data.password,
        allow_record=meeting_data.allow_record
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting


@router.get("", response_model=List[MeetingResponse])
def get_my_meetings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get meetings where user is host or participant
    hosted = db.query(Meeting).filter(Meeting.host_id == current_user.id).all()
    participated = db.query(Meeting).join(Participant).filter(
        Participant.user_id == current_user.id,
        Meeting.status == "active"
    ).all()
    
    # Combine and deduplicate
    meetings_dict = {m.id: m for m in hosted + participated}
    return list(meetings_dict.values())


@router.get("/{code}", response_model=MeetingResponse)
def get_meeting_by_code(code: str, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.code == code.upper()).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="会议不存在")
    return meeting


@router.post("/{code}/join", response_model=ParticipantResponse)
def join_meeting(
    code: str,
    join_data: MeetingJoin,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    meeting = db.query(Meeting).filter(Meeting.code == code.upper()).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    if meeting.status != "active":
        raise HTTPException(status_code=400, detail="会议已结束")
    
    if meeting.password and meeting.password != join_data.password:
        raise HTTPException(status_code=403, detail="会议密码错误")
    
    # Check if already joined
    existing = db.query(Participant).filter(
        Participant.meeting_id == meeting.id,
        Participant.user_id == current_user.id,
        Participant.left_at.is_(None)
    ).first()
    if existing:
        return existing
    
    # Check max participants
    current_count = db.query(Participant).filter(
        Participant.meeting_id == meeting.id,
        Participant.left_at.is_(None)
    ).count()
    if current_count >= meeting.max_participants:
        raise HTTPException(status_code=400, detail="会议人数已满")
    
    participant = Participant(
        meeting_id=meeting.id,
        user_id=current_user.id,
        is_ai=current_user.is_ai
    )
    db.add(participant)
    db.commit()
    db.refresh(participant)
    
    return ParticipantResponse(
        id=participant.id,
        user_id=participant.user_id,
        username=current_user.username,
        is_ai=participant.is_ai,
        joined_at=participant.joined_at
    )


@router.post("/{code}/leave")
def leave_meeting(
    code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    meeting = db.query(Meeting).filter(Meeting.code == code.upper()).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    participant = db.query(Participant).filter(
        Participant.meeting_id == meeting.id,
        Participant.user_id == current_user.id,
        Participant.left_at.is_(None)
    ).first()
    
    if participant:
        participant.left_at = datetime.utcnow()
        db.commit()
    
    return {"message": "已离开会议"}


@router.post("/{code}/end")
async def end_meeting(
    code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    meeting = db.query(Meeting).filter(Meeting.code == code.upper()).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    if meeting.host_id != current_user.id:
        raise HTTPException(status_code=403, detail="只有主持人可以结束会议")
    
    meeting.status = "ended"
    
    # Mark all participants as left
    db.query(Participant).filter(
        Participant.meeting_id == meeting.id,
        Participant.left_at.is_(None)
    ).update({Participant.left_at: datetime.utcnow()})
    
    db.commit()
    
    # Broadcast meeting end via WebSocket
    await manager.broadcast(code.upper(), {
        "type": "meeting_end",
        "message": "会议已由主持人结束"
    })
    
    return {"message": "会议已结束"}


@router.get("/{code}/participants", response_model=List[ParticipantResponse])
def get_participants(
    code: str,
    db: Session = Depends(get_db)
):
    meeting = db.query(Meeting).filter(Meeting.code == code.upper()).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    participants = db.query(Participant).filter(
        Participant.meeting_id == meeting.id,
        Participant.left_at.is_(None)
    ).all()
    
    result = []
    for p in participants:
        user = db.query(User).filter(User.id == p.user_id).first()
        result.append(ParticipantResponse(
            id=p.id,
            user_id=p.user_id,
            username=user.username if user else "Unknown",
            is_ai=p.is_ai,
            joined_at=p.joined_at
        ))
    
    return result


@router.get("/{code}/messages", response_model=List[MessageResponse])
def get_messages(
    code: str,
    db: Session = Depends(get_db)
):
    meeting = db.query(Meeting).filter(Meeting.code == code.upper()).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    messages = db.query(Message).filter(
        Message.meeting_id == meeting.id
    ).order_by(Message.created_at).limit(100).all()
    
    result = []
    for m in messages:
        user = db.query(User).filter(User.id == m.user_id).first()
        result.append(MessageResponse(
            id=m.id,
            user_id=m.user_id,
            username=user.username if user else "Unknown",
            content=m.content,
            created_at=m.created_at
        ))
    
    return result


@router.post("/{code}/messages", response_model=MessageResponse)
def send_message(
    code: str,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    meeting = db.query(Meeting).filter(Meeting.code == code.upper()).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    if meeting.status != "active":
        raise HTTPException(status_code=400, detail="会议已结束")
    
    if not meeting.allow_chat and not current_user.is_ai:
        raise HTTPException(status_code=403, detail="会议禁用了聊天")
    
    if not meeting.allow_ai_speak and current_user.is_ai:
        raise HTTPException(status_code=403, detail="会议不允许 AI 发言")
    
    message = Message(
        meeting_id=meeting.id,
        user_id=current_user.id,
        content=message_data.content
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    
    return MessageResponse(
        id=message.id,
        user_id=message.user_id,
        username=current_user.username,
        content=message.content,
        created_at=message.created_at
    )
