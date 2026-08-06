from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.repositories import user_repo
from app.schemas.role import (
    RoleCreate, RoleOut, PermissionCreate, PermissionOut,
    AssignPermissionRequest, AssignRoleRequest,
)
from app.schemas.user import UserOut
from app.services import auth_service


router = APIRouter(prefix="/admin", tags=["admin: roles & permissions"])


@router.post("/permissions", response_model=PermissionOut, status_code=status.HTTP_201_CREATED)
def create_permission(
    payload: PermissionCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    permission = Permission(code=payload.code, description=payload.description)
    db.add(permission)
    db.commit()
    db.refresh(permission)
    return permission


@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    return db.scalars(select(Permission)).all()


@router.post("/roles", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def create_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    role = Role(name=payload.name, description=payload.description)
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    return db.scalars(select(Role)).all()


@router.post("/roles/{role_id}/permissions", response_model=RoleOut)
def assign_permission_to_role(
    role_id: int,
    payload: AssignPermissionRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    role = db.get(Role, role_id)
    if role is None:
        raise NotFoundError("Role not found")

    permission = db.get(Permission, payload.permission_id)
    if permission is None:
        raise NotFoundError("Permission not found")

    if permission not in role.permissions:
        role.permissions.append(permission)
        db.commit()
        db.refresh(role)

    return role


@router.post("/users/{user_id}/roles", response_model=RoleOut)
def assign_role_to_user(
    user_id: int,
    payload: AssignRoleRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")

    role = db.get(Role, payload.role_id)
    if role is None:
        raise NotFoundError("Role not found")

    if role not in user.roles:
        user.roles.append(role)
        db.commit()

    return role

@router.post("/users/{user_id}/activate", response_model=UserOut)
def activate_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    return auth_service.set_user_active_status(db, user_id, is_active=True)


@router.post("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("Admin")),
):
    return auth_service.set_user_active_status(db, user_id, is_active=False)