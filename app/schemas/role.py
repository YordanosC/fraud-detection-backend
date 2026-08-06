from pydantic import BaseModel, ConfigDict


class PermissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    description: str


class PermissionCreate(BaseModel):
    code: str
    description: str


class RoleCreate(BaseModel):
    name: str
    description: str


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    permissions: list[PermissionOut] = []


class AssignPermissionRequest(BaseModel):
    permission_id: int


class AssignRoleRequest(BaseModel):
    role_id: int