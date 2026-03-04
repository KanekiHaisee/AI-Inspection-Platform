from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# User schemas
class UserCreate(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    created_at: datetime

    class Config:
        from_attributes = True

# Added: Missing schemas for auth
class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

# Project schemas
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None

class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_at: datetime
    user_id: int

    class Config:
        from_attributes = True

# Image schemas
class ImageCreate(BaseModel):
    filename: str
    filepath: str
    project_id: int

class ImageResponse(BaseModel):
    id: int
    filename: str
    filepath: str
    project_id: int
    uploaded_at: datetime

    class Config:
        from_attributes = True

# Settings schemas
class SettingCreate(BaseModel):
    key: str
    value: str

class SettingResponse(BaseModel):
    id: int
    user_id: int
    key: str
    value: str

    class Config:
        from_attributes = True

# Additional schemas for responses with relationships (if needed for APIs)
class ProjectWithImages(ProjectResponse):
    images: List[ImageResponse] = []

class UserWithProjects(UserResponse):
    projects: List[ProjectResponse] = []