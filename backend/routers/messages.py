"""Direct Messaging routes across Employee and Administration roles (FR-34 to FR-37, BR-08)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import (
    AccountStatus,
    Message,
    Notification,
    User,
    UserRole,
)
from backend.schemas.messages import (
    ConversationSummaryOut,
    MessageCreate,
    MessageOut,
    MessagePartnerSummary,
    ThreadMessagesOut,
    UnreadCountOut,
)
from backend.security import require_role

router = APIRouter(prefix="/api/messages", tags=["Messaging"])


def _get_active_messaging_partner_or_404(
    db: Session,
    current_user: User,
    partner_id: int,
) -> User:
    """Resolve active Employee/Administration partner (Admin stays hidden -> 404)."""
    partner = (
        db.query(User)
        .options(
            joinedload(User.employee_profile),
            joinedload(User.company_profile),
        )
        .filter(User.user_id == partner_id)
        .first()
    )
    if (
        partner is None
        or partner.role == UserRole.ADMIN
        or partner.account_status != AccountStatus.ACTIVE
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipient user not found.",
        )

    if partner.user_id == current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot message yourself.",
        )

    return partner


def _to_partner_summary(user: User) -> MessagePartnerSummary:
    emp = getattr(user, "employee_profile", None)
    comp = getattr(user, "company_profile", None)
    return MessagePartnerSummary(
        user_id=user.user_id,
        name=user.name,
        role=user.role,
        company_name=comp.company_name if comp else None,
        badge_type=comp.badge_type if comp else None,
        headline=emp.headline if emp else None,
    )


@router.post("", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def send_message(
    payload: MessageCreate,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> MessageOut:
    """
    Send a direct message between Employee <-> Employee, Employee <-> Administration,
    or Administration <-> Administration, creating an automatic Notification.
    """
    partner = _get_active_messaging_partner_or_404(
        db=db,
        current_user=current_user,
        partner_id=payload.receiver_id,
    )

    msg = Message(
        sender_id=current_user.user_id,
        receiver_id=partner.user_id,
        content=payload.content,
        is_read=False,
    )
    db.add(msg)
    db.add(
        Notification(
            user_id=partner.user_id,
            notification_type="Message",
            message=f"New message from {current_user.name}.",
        )
    )
    db.commit()
    db.refresh(msg)
    return MessageOut.model_validate(msg)


@router.get("/unread-count", response_model=UnreadCountOut)
def get_unread_message_count(
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> UnreadCountOut:
    """Return total unread incoming message count for the authenticated user."""
    count = (
        db.query(Message)
        .filter(
            Message.receiver_id == current_user.user_id,
            Message.is_read.is_(False),
        )
        .count()
    )
    return UnreadCountOut(unread_count=count)


@router.get("/conversations", response_model=list[ConversationSummaryOut])
def list_conversations(
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> list[ConversationSummaryOut]:
    """List conversation threads ordered by most recent message with unread counters."""
    uid = current_user.user_id
    all_messages = (
        db.query(Message)
        .filter(or_(Message.sender_id == uid, Message.receiver_id == uid))
        .order_by(Message.sent_at.desc(), Message.message_id.desc())
        .all()
    )

    if not all_messages:
        return []

    partner_ids: set[int] = set()
    for m in all_messages:
        partner_ids.add(m.receiver_id if m.sender_id == uid else m.sender_id)

    partners = (
        db.query(User)
        .options(
            joinedload(User.employee_profile),
            joinedload(User.company_profile),
        )
        .filter(
            User.user_id.in_(partner_ids),
            User.role != UserRole.ADMIN,
        )
        .all()
    )
    partner_map = {p.user_id: p for p in partners}

    latest_by_partner: dict[int, Message] = {}
    unread_by_partner: dict[int, int] = {}

    for m in all_messages:
        pid = m.receiver_id if m.sender_id == uid else m.sender_id
        if pid not in partner_map:
            continue
        if pid not in latest_by_partner:
            latest_by_partner[pid] = m
        if m.receiver_id == uid and not m.is_read:
            unread_by_partner[pid] = unread_by_partner.get(pid, 0) + 1

    conversations: list[ConversationSummaryOut] = []
    for pid, latest_msg in latest_by_partner.items():
        conversations.append(
            ConversationSummaryOut(
                partner=_to_partner_summary(partner_map[pid]),
                last_message=MessageOut.model_validate(latest_msg),
                unread_count=unread_by_partner.get(pid, 0),
            )
        )
    return conversations


@router.get("/threads/{partner_id}", response_model=ThreadMessagesOut)
def open_message_thread(
    partner_id: int,
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> ThreadMessagesOut:
    """
    Open the chronological message thread with `partner_id` and automatically mark
    all unread incoming messages from that partner as read.
    """
    partner = _get_active_messaging_partner_or_404(
        db=db,
        current_user=current_user,
        partner_id=partner_id,
    )
    uid = current_user.user_id

    unread_incoming = (
        db.query(Message)
        .filter(
            Message.sender_id == partner.user_id,
            Message.receiver_id == uid,
            Message.is_read.is_(False),
        )
        .all()
    )
    marked_count = len(unread_incoming)
    if marked_count > 0:
        for msg in unread_incoming:
            msg.is_read = True
            db.add(msg)
        db.commit()

    thread_messages = (
        db.query(Message)
        .filter(
            or_(
                and_(Message.sender_id == uid, Message.receiver_id == partner.user_id),
                and_(Message.sender_id == partner.user_id, Message.receiver_id == uid),
            )
        )
        .order_by(Message.sent_at.asc(), Message.message_id.asc())
        .limit(limit)
        .all()
    )

    return ThreadMessagesOut(
        partner=_to_partner_summary(partner),
        messages=[MessageOut.model_validate(m) for m in thread_messages],
        marked_read_count=marked_count,
    )


@router.patch("/{message_id}/read", response_model=MessageOut)
def mark_message_read(
    message_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> MessageOut:
    """Mark a single received message as read."""
    msg = db.query(Message).filter(Message.message_id == message_id).first()
    if msg is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found.",
        )
    if msg.receiver_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the recipient can mark this message as read.",
        )
    if not msg.is_read:
        msg.is_read = True
        db.add(msg)
        db.commit()
        db.refresh(msg)
    return MessageOut.model_validate(msg)
