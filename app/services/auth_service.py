from sqlalchemy.orm import Session

from app.core.exceptions import AlreadyExistsError, UnauthorizedError
from app.core.security import verify_password, create_access_token, create_refresh_token
from app.models.user import User
from app.repositories import user_repo
from app.schemas.user import UserCreate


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