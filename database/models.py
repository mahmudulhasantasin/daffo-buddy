"""Pydantic models mirroring the Supabase schema."""
from __future__ import annotations
from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, UUID4


ExamType = Literal["midterm", "final", "both", "quiz", "other"]
FileCategory = Literal[
    "lecture_slide", "class_note", "previous_question",
    "assignment", "lab_report", "book_reference", "other"
]
Visibility = Literal["private", "shared", "public"]


class User(BaseModel):
    id: UUID4
    telegram_id: int
    username: Optional[str] = None
    full_name: Optional[str] = None
    created_at: datetime


class KnowledgeBase(BaseModel):
    id: UUID4
    owner_id: UUID4
    knowledge_id: str           # e.g. UNI-A8F21
    visibility: Visibility = "private"
    created_at: datetime


class Course(BaseModel):
    id: UUID4
    knowledge_base_id: UUID4
    owner_id: UUID4
    course_code: str            # e.g. CSE215
    course_name: str            # e.g. Data Structures
    semester: Optional[str] = None
    created_at: datetime


class File(BaseModel):
    id: UUID4
    owner_id: UUID4
    knowledge_base_id: UUID4
    course_id: UUID4
    telegram_file_id: str
    telegram_chat_id: int
    telegram_message_id: int
    file_name: str
    mime_type: str
    file_size_bytes: int = 0
    exam_type: ExamType
    file_category: FileCategory
    topic: Optional[str] = None
    uploaded_at: datetime


class OAuthSession(BaseModel):
    id: UUID4
    state: str
    code: Optional[str] = None
    code_challenge: str
    client_id: str
    redirect_uri: str
    scope: str = "read"
    knowledge_id: Optional[str] = None
    user_id: Optional[UUID4] = None
    status: Literal["pending", "approved", "denied", "used"] = "pending"
    telegram_notify_msg_id: Optional[int] = None
    expires_at: datetime
    created_at: datetime


class AccessToken(BaseModel):
    id: UUID4
    user_id: UUID4
    knowledge_base_id: UUID4
    refresh_token_hash: str
    client_id: str
    scope: str = "read"
    issued_at: datetime
    expires_at: datetime
    revoked: bool = False


# ---- Lightweight response shapes returned by API / MCP tools ----

class FileInfo(BaseModel):
    """Minimal file info returned to AI clients — no Telegram internals."""
    file_id: str
    file_name: str
    mime_type: str
    file_size_bytes: int
    exam_type: ExamType
    file_category: FileCategory
    topic: Optional[str]
    course_code: str
    course_name: str
    uploaded_at: datetime
    metadata_url: str           # /api/files/{file_id}
    download_url: str           # Signed proxy URL (short-lived)
    preview_url_template: str   # /api/files/{file_id}/pages/{page}


class CourseInfo(BaseModel):
    course_id: str
    course_code: str
    course_name: str
    semester: Optional[str]
    file_count: int


class KnowledgeBaseInfo(BaseModel):
    knowledge_id: str
    visibility: Visibility
    course_count: int
    file_count: int
    courses: list[CourseInfo] = []
