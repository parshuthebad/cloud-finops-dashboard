from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import AuditLog, User
from app.routers.deps import get_current_user
from app.schemas.schemas import AuditLogOut

router = APIRouter(prefix="/api/audit-logs", tags=["Governance & Audit Logs"])


@router.get("", response_model=list[AuditLogOut])
async def list_audit_logs(
    action: str | None = Query(default=None, description="Filter by action prefix, e.g. APPLY_"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = (
        select(AuditLog, User)
        .join(User, AuditLog.user_id == User.id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action}%"))

    rows = (await db.execute(stmt)).all()
    return [
        AuditLogOut(
            id=log.id,
            user_id=log.user_id,
            actor_name=user.full_name,
            actor_email=user.email,
            action=log.action,
            target_resource=log.target_resource,
            details_json=log.details_json,
            created_at=log.created_at,
        )
        for log, user in rows
    ]
