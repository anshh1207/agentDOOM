"""Asymmetric Networking & Connection routes strictly enforcing BR-05 (FR-29 to FR-33)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import (
    AccountStatus,
    Connection,
    ConnectionStatus,
    ConnectionType,
    Notification,
    User,
    UserRole,
)
from backend.schemas.networking import (
    ConnectionCreate,
    ConnectionOut,
    ConnectionRespond,
    NetworkUserSummary,
    NetworkingStatsOut,
)
from backend.security import require_role

router = APIRouter(prefix="/api/networking", tags=["Networking & Connections"])


def _to_network_summary(user: User) -> NetworkUserSummary:
    emp = getattr(user, "employee_profile", None)
    comp = getattr(user, "company_profile", None)
    return NetworkUserSummary(
        user_id=user.user_id,
        name=user.name,
        role=user.role,
        headline=emp.headline if emp else None,
        company_name=comp.company_name if comp else None,
        badge_type=comp.badge_type if comp else None,
        location=emp.location if emp else None,
        industry=comp.industry if comp else None,
    )


def _load_users_map(db: Session, user_ids: set[int]) -> dict[int, User]:
    if not user_ids:
        return {}
    users = (
        db.query(User)
        .options(
            joinedload(User.employee_profile),
            joinedload(User.company_profile),
        )
        .filter(
            User.user_id.in_(user_ids),
            User.role != UserRole.ADMIN,
        )
        .all()
    )
    return {u.user_id: u for u in users}


def _serialize_connections(
    db: Session, rows: list[Connection]
) -> list[ConnectionOut]:
    user_ids: set[int] = set()
    for row in rows:
        user_ids.add(row.sender_id)
        user_ids.add(row.receiver_id)
    users_map = _load_users_map(db, user_ids)

    serialized: list[ConnectionOut] = []
    for row in rows:
        sender = users_map.get(row.sender_id)
        receiver = users_map.get(row.receiver_id)
        if sender is None or receiver is None:
            continue
        serialized.append(
            ConnectionOut(
                connection_id=row.connection_id,
                sender_id=row.sender_id,
                receiver_id=row.receiver_id,
                connection_type=row.connection_type,
                status=row.status,
                created_at=row.created_at,
                sender=_to_network_summary(sender),
                receiver=_to_network_summary(receiver),
            )
        )
    return serialized


def _validate_asymmetric_connection(
    sender: User,
    receiver_id: int,
    connection_type: ConnectionType,
    db: Session,
) -> User:
    """
    Validate BR-01 (hidden Admin) and BR-05 (asymmetric connection permissions).

    - Employee -> can Connect with Employee; can Connect/Follow Administration.
    - Administration -> can Connect/Follow Administration ONLY.
    - Administration -> Employee is STRICTLY BLOCKED with HTTP 403 Forbidden.
    """
    target = (
        db.query(User)
        .options(
            joinedload(User.employee_profile),
            joinedload(User.company_profile),
        )
        .filter(User.user_id == receiver_id)
        .first()
    )

    if (
        target is None
        or target.role == UserRole.ADMIN
        or target.account_status != AccountStatus.ACTIVE
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target user not found.",
        )

    if target.user_id == sender.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot connect with or follow yourself.",
        )

    # BR-05 STRICT BLOCK: Administration MUST NEVER connect with or follow Employee
    if sender.role == UserRole.ADMINISTRATION and target.role == UserRole.EMPLOYEE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Administration accounts are not permitted to follow or connect "
                "with Employee accounts (BR-05)."
            ),
        )

    if (
        sender.role == UserRole.EMPLOYEE
        and target.role == UserRole.EMPLOYEE
        and connection_type == ConnectionType.FOLLOW
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Employees can send connection requests to other Employees, "
                "or connect/follow Administration accounts."
            ),
        )

    return target


def enforce_connection_permission(
    payload: ConnectionCreate,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> tuple[User, User, ConnectionCreate]:
    """API dependency enforcing BR-05 for connection/follow payloads."""
    target = _validate_asymmetric_connection(
        sender=current_user,
        receiver_id=payload.receiver_id,
        connection_type=payload.connection_type,
        db=db,
    )
    return current_user, target, payload


def enforce_follow_permission(
    receiver_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> tuple[User, User]:
    """API dependency enforcing BR-05 for direct follow requests."""
    target = _validate_asymmetric_connection(
        sender=current_user,
        receiver_id=receiver_id,
        connection_type=ConnectionType.FOLLOW,
        db=db,
    )
    return current_user, target


def _create_connection_record(
    db: Session,
    sender: User,
    target: User,
    connection_type: ConnectionType,
) -> ConnectionOut:
    # Prevent duplicate exact relationship or opposite-direction pending/accepted Connect
    if connection_type == ConnectionType.CONNECT:
        existing = (
            db.query(Connection)
            .filter(
                Connection.connection_type == ConnectionType.CONNECT,
                or_(
                    and_(
                        Connection.sender_id == sender.user_id,
                        Connection.receiver_id == target.user_id,
                    ),
                    and_(
                        Connection.sender_id == target.user_id,
                        Connection.receiver_id == sender.user_id,
                    ),
                ),
            )
            .first()
        )
    else:
        existing = (
            db.query(Connection)
            .filter(
                Connection.sender_id == sender.user_id,
                Connection.receiver_id == target.user_id,
                Connection.connection_type == ConnectionType.FOLLOW,
            )
            .first()
        )

    if existing is not None:
        if existing.status == ConnectionStatus.REJECTED:
            existing.sender_id = sender.user_id
            existing.receiver_id = target.user_id
            existing.status = (
                ConnectionStatus.ACCEPTED
                if connection_type == ConnectionType.FOLLOW
                else ConnectionStatus.PENDING
            )
            db.add(existing)
            db.commit()
            db.refresh(existing)
            return _serialize_connections(db, [existing])[0]

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A {connection_type.value} relationship already exists with this user.",
        )

    initial_status = (
        ConnectionStatus.ACCEPTED
        if connection_type == ConnectionType.FOLLOW
        else ConnectionStatus.PENDING
    )
    connection = Connection(
        sender_id=sender.user_id,
        receiver_id=target.user_id,
        connection_type=connection_type,
        status=initial_status,
    )
    db.add(connection)

    verb = "started following you" if connection_type == ConnectionType.FOLLOW else "sent you a connection request"
    db.add(
        Notification(
            user_id=target.user_id,
            notification_type="Connection",
            message=f"{sender.name} {verb}.",
        )
    )

    db.commit()
    db.refresh(connection)
    return _serialize_connections(db, [connection])[0]


@router.post(
    "/connections",
    response_model=ConnectionOut,
    status_code=status.HTTP_201_CREATED,
)
def send_connection_or_follow(
    validated: tuple[User, User, ConnectionCreate] = Depends(
        enforce_connection_permission
    ),
    db: Session = Depends(get_db),
) -> ConnectionOut:
    """Create a Connect or Follow relationship (BR-05 enforced at dependency layer)."""
    sender, target, payload = validated
    return _create_connection_record(
        db=db,
        sender=sender,
        target=target,
        connection_type=payload.connection_type,
    )


@router.post(
    "/follow/{receiver_id}",
    response_model=ConnectionOut,
    status_code=status.HTTP_201_CREATED,
)
def follow_company(
    validated: tuple[User, User] = Depends(enforce_follow_permission),
    db: Session = Depends(get_db),
) -> ConnectionOut:
    """Follow an Administration account (BR-05 enforced at dependency layer)."""
    sender, target = validated
    return _create_connection_record(
        db=db,
        sender=sender,
        target=target,
        connection_type=ConnectionType.FOLLOW,
    )


@router.patch("/connections/{connection_id}/respond", response_model=ConnectionOut)
def respond_to_connection_request(
    connection_id: int,
    payload: ConnectionRespond,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> ConnectionOut:
    """Accept or reject an incoming pending connection request."""
    conn = (
        db.query(Connection)
        .filter(Connection.connection_id == connection_id)
        .first()
    )
    if conn is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection request not found.",
        )

    if conn.receiver_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the recipient can respond to this connection request.",
        )

    if conn.status != ConnectionStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Connection request is already {conn.status.value}.",
        )

    conn.status = payload.status
    db.add(
        Notification(
            user_id=conn.sender_id,
            notification_type="Connection",
            message=f"{current_user.name} {payload.status.value.lower()} your connection request.",
        )
    )
    db.add(conn)
    db.commit()
    db.refresh(conn)
    return _serialize_connections(db, [conn])[0]


@router.delete("/connections/{connection_id}")
def remove_connection_or_unfollow(
    connection_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Withdraw, disconnect, or unfollow an existing relationship."""
    conn = (
        db.query(Connection)
        .filter(Connection.connection_id == connection_id)
        .first()
    )
    if conn is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection not found.",
        )

    if current_user.user_id not in (conn.sender_id, conn.receiver_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to remove this connection.",
        )

    db.delete(conn)
    db.commit()
    return {"message": "Connection removed."}


@router.get("/connections", response_model=list[ConnectionOut])
def list_my_connections(
    status_filter: ConnectionStatus | None = Query(
        default=ConnectionStatus.ACCEPTED, alias="status"
    ),
    connection_type: ConnectionType | None = Query(default=None),
    direction: str = Query(default="all", pattern="^(all|incoming|outgoing)$"),
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> list[ConnectionOut]:
    """List connections/follows involving the authenticated user."""
    query = db.query(Connection)

    if direction == "incoming":
        query = query.filter(Connection.receiver_id == current_user.user_id)
    elif direction == "outgoing":
        query = query.filter(Connection.sender_id == current_user.user_id)
    else:
        query = query.filter(
            or_(
                Connection.sender_id == current_user.user_id,
                Connection.receiver_id == current_user.user_id,
            )
        )

    if status_filter is not None:
        query = query.filter(Connection.status == status_filter)
    if connection_type is not None:
        query = query.filter(Connection.connection_type == connection_type)

    rows = query.order_by(Connection.created_at.desc()).all()
    return _serialize_connections(db, rows)


@router.get("/suggestions", response_model=list[NetworkUserSummary])
def get_connection_suggestions(
    limit: int = Query(default=20, ge=1, le=50),
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> list[NetworkUserSummary]:
    """
    Suggest eligible profiles to connect with or follow.

    - Strictly excludes hidden UserRole.ADMIN accounts (BR-01).
    - Strictly enforces BR-05: Administration users only receive Administration suggestions.
    """
    existing_rows = (
        db.query(Connection)
        .filter(
            or_(
                Connection.sender_id == current_user.user_id,
                Connection.receiver_id == current_user.user_id,
            ),
            Connection.status != ConnectionStatus.REJECTED,
        )
        .all()
    )
    excluded_ids = {current_user.user_id}
    for row in existing_rows:
        excluded_ids.add(row.sender_id)
        excluded_ids.add(row.receiver_id)

    allowed_target_roles = (
        [UserRole.EMPLOYEE, UserRole.ADMINISTRATION]
        if current_user.role == UserRole.EMPLOYEE
        else [UserRole.ADMINISTRATION]
    )

    candidates = (
        db.query(User)
        .options(
            joinedload(User.employee_profile),
            joinedload(User.company_profile),
        )
        .filter(
            User.user_id.notin_(excluded_ids),
            User.role.in_(allowed_target_roles),
            User.account_status == AccountStatus.ACTIVE,
        )
        .order_by(User.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_to_network_summary(u) for u in candidates]


@router.get("/stats", response_model=NetworkingStatsOut)
def get_networking_stats(
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> NetworkingStatsOut:
    """Return connection, follower, following, and pending request counters."""
    uid = current_user.user_id
    connections_count = (
        db.query(Connection)
        .filter(
            Connection.connection_type == ConnectionType.CONNECT,
            Connection.status == ConnectionStatus.ACCEPTED,
            or_(Connection.sender_id == uid, Connection.receiver_id == uid),
        )
        .count()
    )
    followers_count = (
        db.query(Connection)
        .filter(
            Connection.connection_type == ConnectionType.FOLLOW,
            Connection.status == ConnectionStatus.ACCEPTED,
            Connection.receiver_id == uid,
        )
        .count()
    )
    following_count = (
        db.query(Connection)
        .filter(
            Connection.connection_type == ConnectionType.FOLLOW,
            Connection.status == ConnectionStatus.ACCEPTED,
            Connection.sender_id == uid,
        )
        .count()
    )
    pending_incoming_count = (
        db.query(Connection)
        .filter(
            Connection.connection_type == ConnectionType.CONNECT,
            Connection.status == ConnectionStatus.PENDING,
            Connection.receiver_id == uid,
        )
        .count()
    )
    pending_outgoing_count = (
        db.query(Connection)
        .filter(
            Connection.connection_type == ConnectionType.CONNECT,
            Connection.status == ConnectionStatus.PENDING,
            Connection.sender_id == uid,
        )
        .count()
    )
    return NetworkingStatsOut(
        connections_count=connections_count,
        followers_count=followers_count,
        following_count=following_count,
        pending_incoming_count=pending_incoming_count,
        pending_outgoing_count=pending_outgoing_count,
    )
