import asyncio
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.factory import get_cloud_adapter
from app.core.database import get_db
from app.models import (
    AuditLog,
    CloudAccount,
    CloudProvider,
    CloudResource,
    RecommendationStatus,
    ResourceStatus,
    SavingsRecommendation,
    User,
    UserRole,
)
from app.routers.deps import get_current_user, require_roles
from app.schemas.schemas import DismissRequest, RecommendationOut
from app.services.cache import invalidate_analytics_cache

router = APIRouter(prefix="/api/recommendations", tags=["Resource Optimizer"])


def _serialize_recommendation(rec: SavingsRecommendation, res: CloudResource, acc: CloudAccount) -> RecommendationOut:
    return RecommendationOut(
        id=rec.id,
        resource_id=res.id,
        provider=acc.provider,
        account_name=acc.account_name,
        resource_name=res.resource_name,
        resource_type=res.resource_type,
        region=res.region,
        avg_cpu_pct=res.avg_cpu_pct,
        is_attached=res.is_attached,
        days_idle=res.days_idle,
        monthly_cost_usd=float(res.monthly_cost_usd),
        resource_status=res.status,
        category=rec.category,
        title=rec.title,
        action_type=rec.action_type,
        estimated_monthly_savings=float(rec.estimated_monthly_savings),
        status=rec.status,
        updated_at=rec.updated_at,
    )


@router.get("", response_model=list[RecommendationOut])
async def list_recommendations(
    status_filter: RecommendationStatus | None = Query(default=None, alias="status"),
    provider: CloudProvider | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = (
        select(SavingsRecommendation, CloudResource, CloudAccount)
        .join(CloudResource, SavingsRecommendation.resource_id == CloudResource.id)
        .join(CloudAccount, CloudResource.account_id == CloudAccount.id)
        .order_by(SavingsRecommendation.estimated_monthly_savings.desc())
        .limit(limit)
        .offset(offset)
    )
    if status_filter:
        stmt = stmt.where(SavingsRecommendation.status == status_filter)
    if provider:
        stmt = stmt.where(CloudAccount.provider == provider)

    rows = (await db.execute(stmt)).all()
    return [_serialize_recommendation(rec, res, acc) for rec, res, acc in rows]


@router.post("/{recommendation_id}/apply", response_model=RecommendationOut)
async def apply_recommendation(
    recommendation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINOPS_ADMIN, UserRole.ENGINEER)),
):
    stmt = (
        select(SavingsRecommendation, CloudResource, CloudAccount)
        .join(CloudResource, SavingsRecommendation.resource_id == CloudResource.id)
        .join(CloudAccount, CloudResource.account_id == CloudAccount.id)
        .where(SavingsRecommendation.id == recommendation_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    rec, res, acc = row
    if rec.status == RecommendationStatus.APPLIED:
        raise HTTPException(status_code=400, detail="Recommendation already applied")

    adapter = get_cloud_adapter(acc)
    execution_result = await asyncio.to_thread(
        adapter.execute_action, res.external_resource_id, rec.action_type.value
    )

    rec.status = RecommendationStatus.APPLIED
    rec.approved_by = current_user.id
    rec.updated_at = datetime.now(timezone.utc)
    res.status = ResourceStatus.ARCHIVED if rec.action_type.value == "ARCHIVE_STORAGE" else ResourceStatus.STOPPED

    db.add(
        AuditLog(
            user_id=current_user.id,
            action=f"APPLY_{rec.action_type.value}",
            target_resource=res.resource_name,
            details_json={
                "recommendation_id": str(rec.id),
                "estimated_monthly_savings_usd": float(rec.estimated_monthly_savings),
                "execution": execution_result,
            },
        )
    )
    await db.commit()
    await invalidate_analytics_cache()
    return _serialize_recommendation(rec, res, acc)


@router.post("/{recommendation_id}/dismiss", response_model=RecommendationOut)
async def dismiss_recommendation(
    recommendation_id: uuid.UUID,
    payload: DismissRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINOPS_ADMIN, UserRole.ENGINEER)),
):
    stmt = (
        select(SavingsRecommendation, CloudResource, CloudAccount)
        .join(CloudResource, SavingsRecommendation.resource_id == CloudResource.id)
        .join(CloudAccount, CloudResource.account_id == CloudAccount.id)
        .where(SavingsRecommendation.id == recommendation_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    rec, res, acc = row
    if rec.status == RecommendationStatus.APPLIED:
        raise HTTPException(
            status_code=400,
            detail="Cannot dismiss a recommendation that has already been applied.",
        )

    rec.status = RecommendationStatus.DISMISSED
    rec.approved_by = current_user.id
    rec.updated_at = datetime.now(timezone.utc)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="DISMISS_RECOMMENDATION",
            target_resource=res.resource_name,
            details_json={"recommendation_id": str(rec.id), "reason": payload.reason},
        )
    )
    await db.commit()
    await invalidate_analytics_cache()
    return _serialize_recommendation(rec, res, acc)
