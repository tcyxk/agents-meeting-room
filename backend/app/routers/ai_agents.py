from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import secrets

from ..database import get_db
from ..models import User
from ..schemas import UserResponse
from .auth import get_current_user

router = APIRouter(prefix="/api/ai", tags=["ai_agents"])


@router.post("/register", response_model=dict)
def register_ai_agent(
    username: str,
    db: Session = Depends(get_db)
):
    """注册一个 AI 代理账号（管理员或系统调用）"""
    # 检查用户名是否已存在
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    # 生成 API Key
    api_key = secrets.token_hex(32)
    
    # 创建 AI 用户
    user = User(
        username=username,
        password="",  # AI 代理不需要密码
        is_ai=True,
        api_key=api_key
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return {
        "id": user.id,
        "username": user.username,
        "api_key": api_key,
        "is_ai": user.is_ai
    }


@router.get("/me", response_model=UserResponse)
def get_ai_me(current_user: User = Depends(get_current_user)):
    """获取 AI 代理自身信息"""
    if not current_user.is_ai:
        raise HTTPException(status_code=403, detail="此接口仅对 AI 代理开放")
    return current_user


@router.get("/meetings", response_model=list)
def list_available_meetings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """列出当前可加入的会议"""
    from ..models import Meeting, Participant
    
    if not current_user.is_ai:
        raise HTTPException(status_code=403, detail="此接口仅对 AI 代理开放")
    
    # 获取 active 状态的会议
    meetings = db.query(Meeting).filter(Meeting.status == "active").all()
    
    result = []
    for m in meetings:
        # 检查是否已在会议中
        already_in = db.query(Participant).filter(
            Participant.meeting_id == m.id,
            Participant.user_id == current_user.id,
            Participant.left_at.is_(None)
        ).first()
        
        result.append({
            "id": m.id,
            "code": m.code,
            "name": m.name,
            "host_id": m.host_id,
            "allow_ai_speak": m.allow_ai_speak,
            "allow_chat": m.allow_chat,
            "status": m.status,
            "already_joined": already_in is not None
        })
    
    return result
