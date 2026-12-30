"""Pydantic v2 schemas for Asymmetric Networking & Connections (FR-29 to FR-33, BR-05)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.models import BadgeType, ConnectionStatus, ConnectionType, UserRole


class ConnectionCreate(BaseModel):
    """Request to create a Connect or Follow relationship."""

    receiver_id: int = Field(..., ge=1)
    connection_type: ConnectionType = ConnectionType.CONNECT


class ConnectionRespond(BaseModel):
    """Accept or reject a pending connection request."""

    status: Literal[ConnectionStatus.ACCEPTED, ConnectionStatus.REJECTED]


class NetworkUserSummary(BaseModel):
    """Public summary of a connected or suggested user (Admin never exposed)."""

    user_id: int
    name: str
    role: UserRole
    headline: str | None = None
    company_name: str | None = None
    badge_type: BadgeType | None = None
    location: str | None = None
    industry: str | None = None


class ConnectionOut(BaseModel):
    """Serialized connection or follow relationship."""

    model_config = ConfigDict(from_attributes=True)

    connection_id: int
    sender_id: int
    receiver_id: int
    connection_type: ConnectionType
    status: ConnectionStatus
    created_at: datetime
    sender: NetworkUserSummary | None = None
    receiver: NetworkUserSummary | None = None


class NetworkingStatsOut(BaseModel):
    """Summary counts of connections, followers, following, and pending requests."""

    connections_count: int
    followers_count: int
    following_count: int
    pending_incoming_count: int
    pending_outgoing_count: int
