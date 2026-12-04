from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.models import User

from app.schemas.auth import(
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse,
    RefreshRequest,
    LogoutRequest,
    UpdateProfileRequest,
    ChangePasswordRequest,
    MessageResponse,
)

from app.core.security import decode_token

from app.services.auth_service import (
    register_user,
    authenticate_user,
    login_user,
    refresh_tokens,
    logout_user,
    change_user_password
)
router = APIRouter(prefix="/auth", tags=["Authentication"])

bearer_scheme = HTTPBearer()

def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
        db: Session = Depends(get_db),
):
    token = credentials.credentials
    payload = decode_token(token)

    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    try:
        user_id = int (payload["sub"])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid token Subject")

    user = db.query(User).filter(User.id == user_id).first()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user


def get_current_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user

@router.post("/register", response_model= UserResponse,status_code=201)

def register(data: RegisterRequest, db: Session = Depends(get_db)):
    user = register_user(db=db, full_name=data.full_name, email=str(data.email), password=data.password)
    if user is None:
        raise HTTPException(status_code=409, detail="Email is already registered")
    return user


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, str(data.email), data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return login_user(db, user)


@router.post("/refresh", response_model=TokenResponse)
def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    tokens = refresh_tokens(db, data.refresh_token)
    if not tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    return tokens


@router.post("/logout", response_model=MessageResponse)
def logout(data: LogoutRequest, db: Session = Depends(get_db)):
    logout_user(db, data.refresh_token)
    return {"message": "Logged out successfully"}


@router.get("/me",response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/admin/me", response_model=UserResponse)
def admin_me(current_user: User = Depends(get_current_admin)):
    return current_user

@router.patch("/me",response_model=UserResponse)
def update_profile(data: UpdateProfileRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    email = str(data.email).strip().lower()
    existing_user = db.query(User).filter(
        User.email == email,
        User.id != current_user.id,
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    current_user.full_name = data.full_name.strip()
    current_user.email = email
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/change_pass", response_model=MessageResponse)
def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    success = change_user_password(
        db,
        current_user,
        data.old_password,
        data.new_password
    )
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )
    return {
        "message": "Password changed successfully. Please log in again."
    }
