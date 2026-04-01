# Meeting Service - business logic for meetings

def generate_meeting_code(db, length=8):
    """Generate a unique meeting code"""
    import secrets
    from ..models import Meeting
    
    while True:
        code = secrets.token_hex(length // 2).upper()
        existing = db.query(Meeting).filter(Meeting.code == code).first()
        if not existing:
            return code
