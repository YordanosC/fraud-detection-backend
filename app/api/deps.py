from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories import user_repo

from fastapi import HTTPException, status as http_status

from app.core.exceptions import PermissionDeniedError

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials
    try:
        payload = decode_token(token)
    except JWTError:
        raise UnauthorizedError("Could not validate credentials")

    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid token type")

    user_id = payload.get("sub")
    if user_id is None:
        raise UnauthorizedError("Could not validate credentials")

    user = user_repo.get_by_id(db, int(user_id))
    if user is None:
        raise UnauthorizedError("User no longer exists")

    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated")

    return user

def require_role(*allowed_roles: str):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.is_superuser:
            return current_user

        user_role_names = {role.name for role in current_user.roles}
        if not user_role_names.intersection(allowed_roles):
            raise PermissionDeniedError(
                f"This action requires one of the following roles: {', '.join(allowed_roles)}"
            )
        return current_user

    return dependency


def require_permission(*required_permissions: str):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.is_superuser:
            return current_user

        user_permission_codes = {
            perm.code for role in current_user.roles for perm in role.permissions
        }
        if not user_permission_codes.issuperset(required_permissions):
            raise PermissionDeniedError(
                f"This action requires the following permission(s): {', '.join(required_permissions)}"
            )
        return current_user

    return dependency