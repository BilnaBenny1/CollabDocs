from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class DemoLoginRequest(BaseModel):
    role: Literal["owner", "collaborator"]


class DemoLoginTicketResponse(BaseModel):
    ticket: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str


class DocumentCreate(BaseModel):
    title: str = Field(default="Untitled Document", min_length=1, max_length=200)
    content: dict = Field(default_factory=lambda: {"type": "doc", "content": [{"type": "paragraph"}]})

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be empty")
        return value

    @field_validator("content")
    @classmethod
    def content_is_tiptap_document(cls, value: dict) -> dict:
        if value.get("type") != "doc" or not isinstance(value.get("content"), list):
            raise ValueError("Content must be a Tiptap document with a content list")
        return value


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: dict | None = None

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be empty")
        return value

    @field_validator("content")
    @classmethod
    def content_is_tiptap_document(cls, value: dict | None) -> dict | None:
        if value is not None and (value.get("type") != "doc" or not isinstance(value.get("content"), list)):
            raise ValueError("Content must be a Tiptap document with a content list")
        return value


class DocumentResponse(BaseModel):
    id: str
    title: str
    content: dict
    owner_id: str
    owner_name: str
    owner_email: str
    permission: Literal["owner", "editor", "viewer"]
    created_at: datetime
    updated_at: datetime


class ShareCreate(BaseModel):
    email: EmailStr
    permission: Literal["editor", "viewer"]


class CollaboratorResponse(BaseModel):
    id: str
    user_id: str
    name: str
    email: EmailStr
    permission: Literal["editor", "viewer"]
    created_at: datetime
