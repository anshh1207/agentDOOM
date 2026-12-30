"""Pydantic v2 schemas for Direct Messaging (FR-34 to FR-37, BR-08)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.models import BadgeType, UserRole


class MessageCreate(BaseModel):
    """Send a direct message to an Employee or Administration account."""

    receiver_id: int = Field(..., ge=1)
    content: str = Field(..., min_length=1, max_length=5000)

    @field_validator("content")
    @classmethod
    def clean_content(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Message content must not be empty.")
        return cleaned


class MessageOut(BaseModel):
    """Serialized direct message."""

    model_config = ConfigDict(from_attributes=True)

    message_id: int
    sender_id: int
    receiver_id: int
    content: str
    is_read: bool
    sent_at: datetime


class MessagePartnerSummary(BaseModel):
    """Summary of the other participant in a message thread."""

    user_id: int
    name: str
    role: UserRole
    company_name: str | None = None
    badge_type: BadgeType | None = None
    headline: str | None = None


class ConversationSummaryOut(BaseModel):
    """Conversation thread preview with per-thread unread badge count."""

    partner: MessagePartnerSummary
    last_message: MessageOut
    unread_count: int


class ThreadMessagesOut(BaseModel):
    """Full chronological message thread with mark-read count."""

    partner: MessagePartnerSummary
    messages: list[MessageOut]
    marked_read_count: int


class UnreadCountOut(BaseModel):
    """Total unread incoming message count."""

    unread_count: int
