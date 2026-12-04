from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models import User, UserSession
from app.core.security import (hash_password, verify_password, create_access_token, create_refresh_token, decode_token, hash_token)

def create_token_pair(db: Session, user: User):
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    payload = decode_token(refresh_token)

    if payload is None:
        raise ValueError("Invalid refresh token")

    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)

    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_token),
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

def register_user(db: Session, full_name: str, email: str, password: str):
    email = email.strip().lower()
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        return None
    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def authenticate_user(db: Session, email: str, password: str):
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user

def login_user(db: Session, user: User):
    return create_token_pair(db, user)

def refresh_tokens(db: Session, old_refresh_token: str):
    payload = decode_token(old_refresh_token)
    if not payload or payload.get("type") != "refresh":
        return None

    try:
        # The token subject identifies the user whose session is being rotated.
        user_id = int(payload["sub"])
    except (KeyError, ValueError, TypeError):
        return None
    token_hash = hash_token(old_refresh_token)

    session = db.query(UserSession).filter(
        UserSession.user_id == user_id,
        UserSession.refresh_token_hash == token_hash).first()

    if not session:
        return None

    now = datetime.now(timezone.utc)
    expires_at = session.expires_at

    #SQLite may return a naive datetime

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        db.delete(session)
        db.commit()
        return None

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        db.delete(session)
        db.commit()
        return None
    db.delete(session)
    db.commit()
    return create_token_pair(db, user)

def logout_user(db: Session, refresh_token: str):
    payload = decode_token(refresh_token)

    if not payload or payload.get("type") != "refresh":
        return False

    token_hash = hash_token(refresh_token)

    session = db.query(UserSession).filter(
        UserSession.refresh_token_hash == token_hash
    ).first()

    if session:
        db.delete(session)
        db.commit()

    return True

def change_user_password(db: Session, user: User, current_password: str, new_password: str):
    if not verify_password(current_password, user.password_hash):
        return False

    user.password_hash = hash_password(new_password)
    db.query(UserSession).filter(UserSession.user_id == user.id).delete()
    db.commit()
    return True
