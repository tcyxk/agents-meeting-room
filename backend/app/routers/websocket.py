from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session
from typing import Dict, List
from datetime import datetime
import json

from ..database import SessionLocal
from ..models import User, Meeting, Participant, Message

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    def __init__(self):
        # meeting_code -> list of websockets
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # websocket -> user info
        self.user_info: Dict[WebSocket, dict] = {}

    async def connect(self, websocket: WebSocket, meeting_code: str, user_id: int, username: str, is_ai: bool):
        await websocket.accept()
        if meeting_code not in self.active_connections:
            self.active_connections[meeting_code] = []
        self.active_connections[meeting_code].append(websocket)
        self.user_info[websocket] = {
            "user_id": user_id,
            "username": username,
            "is_ai": is_ai,
            "meeting_code": meeting_code
        }

    def disconnect(self, websocket: WebSocket):
        if websocket in self.user_info:
            meeting_code = self.user_info[websocket]["meeting_code"]
            if meeting_code in self.active_connections:
                if websocket in self.active_connections[meeting_code]:
                    self.active_connections[meeting_code].remove(websocket)
                if not self.active_connections[meeting_code]:
                    del self.active_connections[meeting_code]
            del self.user_info[websocket]

    async def broadcast(self, meeting_code: str, message: dict):
        if meeting_code in self.active_connections:
            dead = []
            for connection in self.active_connections[meeting_code]:
                try:
                    await connection.send_json(message)
                except:
                    dead.append(connection)
            # clean dead connections
            for d in dead:
                self.disconnect(d)

    def get_participants(self, meeting_code: str) -> List[dict]:
        participants = []
        for ws, info in self.user_info.items():
            if info["meeting_code"] == meeting_code:
                participants.append({
                    "user_id": info["user_id"],
                    "username": info["username"],
                    "is_ai": info["is_ai"]
                })
        return participants


manager = ConnectionManager()


def validate_ws_token(token: str):
    """Validate JWT token and return user info"""
    if not token:
        return None
    try:
        from jose import JWTError, jwt
        from .auth import SECRET_KEY, ALGORITHM
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        is_ai = payload.get("is_ai", False)
        if user_id is None:
            return None
        return {"user_id": int(user_id), "is_ai": is_ai}
    except:
        return None


@router.websocket("/ws/meeting/{code}")
async def websocket_endpoint(websocket: WebSocket, code: str, token: str = Query(None)):
    code = code.upper()
    
    # Validate token if provided
    user_id = 0
    username = "Guest"
    is_ai = False
    
    if token:
        user_info = validate_ws_token(token)
        if user_info:
            user_id = user_info["user_id"]
            is_ai = user_info["is_ai"]
            db = SessionLocal()
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if user:
                    username = user.username
            finally:
                db.close()
    
    # Verify meeting exists and is active
    db = SessionLocal()
    try:
        meeting = db.query(Meeting).filter(Meeting.code == code).first()
        if not meeting:
            await websocket.close(code=4004, reason="会议不存在")
            return
        if meeting.status != "active":
            await websocket.close(code=4005, reason="会议已结束")
            return
    finally:
        db.close()
    
    await manager.connect(websocket, code, user_id, username, is_ai)
    
    # Broadcast user joined
    await manager.broadcast(code, {
        "type": "join",
        "user_id": user_id,
        "username": username,
        "is_ai": is_ai
    })
    
    # Send current participants to new user
    participants = manager.get_participants(code)
    await websocket.send_json({
        "type": "participants_update",
        "participants": participants
    })
    
    try:
        while True:
            data = await websocket.receive_text()
            try:
                message_data = json.loads(data)
            except:
                continue
            
            msg_type = message_data.get("type")
            
            if msg_type == "message":
                content = message_data.get("content", "").strip()
                if not content:
                    continue
                
                # Persist message to DB
                db = SessionLocal()
                try:
                    meeting_obj = db.query(Meeting).filter(Meeting.code == code).first()
                    if meeting_obj and meeting_obj.status == "active":
                        msg = Message(
                            meeting_id=meeting_obj.id,
                            user_id=user_id,
                            content=content
                        )
                        db.add(msg)
                        db.commit()
                        db.refresh(msg)
                        
                        # Broadcast to all
                        await manager.broadcast(code, {
                            "type": "message",
                            "user_id": user_id,
                            "username": username,
                            "content": content,
                            "is_ai": is_ai,
                            "created_at": msg.created_at.isoformat() if msg.created_at else datetime.utcnow().isoformat()
                        })
                finally:
                    db.close()
                    
            elif msg_type == "join":
                # Update user info (token-based re-auth)
                if token:
                    user_info = validate_ws_token(token)
                    if user_info:
                        user_id = user_info["user_id"]
                        is_ai = user_info["is_ai"]
                        db = SessionLocal()
                        try:
                            user = db.query(User).filter(User.id == user_id).first()
                            if user:
                                username = user.username
                        finally:
                            db.close()
                
                if websocket in manager.user_info:
                    manager.user_info[websocket]["user_id"] = user_id
                    manager.user_info[websocket]["username"] = username
                    manager.user_info[websocket]["is_ai"] = is_ai
                
                await manager.broadcast(code, {
                    "type": "participants_update",
                    "participants": manager.get_participants(code)
                })
                
            elif msg_type == "leave":
                break
                
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)
        await manager.broadcast(code, {
            "type": "leave",
            "user_id": user_id,
            "username": username,
            "is_ai": is_ai
        })
        await manager.broadcast(code, {
            "type": "participants_update",
            "participants": manager.get_participants(code)
        })
