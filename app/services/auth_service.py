from sqlalchemy.orm import Session

from app.core.exceptions import AlreadyExistsError, UnauthorizedError
from app.core.security import verify_password, create_access_token, create_refresh_token
from app.models.user import User
from app.repositories import user_repo
from app.schemas.user import UserCreate
from jose import JWTError
from app.core.security import decode_token
from app.core.security import hash_password
from app.core.exceptions import NotFoundError
from jose import JWTError
from app.core.security import create_password_reset_token, decode_password_reset_token
from app.services.email_service import send_password_reset_email



def register_user(db: Session, user_in: UserCreate) -> User:
    existing = user_repo.get_by_email(db, user_in.email)
    if existing is not None:
        raise AlreadyExistsError("An account with this email already exists")

    return user_repo.create(db, user_in)


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = user_repo.get_by_email(db, email)

    if user is None or not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Incorrect email or password")

    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated")

    return user


def login(db: Session, email: str, password: str) -> dict[str, str]:
    user = authenticate_user(db, email, password)

    access_token = create_access_token(subject=str(user.id))
    refresh_token = create_refresh_token(subject=str(user.id))

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }

def refresh_access_token(db: Session, refresh_token: str) -> dict[str, str]:
    try:
        payload = decode_token(refresh_token)
    except JWTError:
        raise UnauthorizedError("Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise UnauthorizedError("Invalid token type")

    user_id = payload.get("sub")
    user = user_repo.get_by_id(db, int(user_id)) if user_id else None

    if user is None or not user.is_active:
        raise UnauthorizedError("User no longer exists or is inactive")

    new_access_token = create_access_token(subject=str(user.id))

    return {
        "access_token": new_access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }

def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.hashed_password):
        raise UnauthorizedError("Current password is incorrect")

    user.hashed_password = hash_password(new_password)
    db.commit()

def set_user_active_status(db: Session, user_id: int, is_active: bool) -> User:
    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")

    return user_repo.update(db, user, is_active=is_active)

def request_password_reset(db: Session, email: str) -> None:
    user = user_repo.get_by_email(db, email)
    if user is not None:
        reset_token = create_password_reset_token(subject=str(user.id))
        send_password_reset_email(user.email, reset_token)
    # Deliberately no branch for "user is None" — same response either way, no exception raised


def reset_password(db: Session, token: str, new_password: str) -> None:
    try:
        user_id = decode_password_reset_token(token)
    except JWTError:
        raise UnauthorizedError("Invalid or expired reset token")

    user = user_repo.get_by_id(db, int(user_id))
    if user is None:
        raise UnauthorizedError("Invalid or expired reset token")

    user.hashed_password = hash_password(new_password)
    db.commit()