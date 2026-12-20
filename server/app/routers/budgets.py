from datetime import date, timedelta
from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import (
    AuditLog,
    Budget,
    BudgetProvider,
    CloudAccount,
    CloudProvider,
    DailyCost,
    User,
    UserRole,
)
from app.routers.deps import get_current_user, require_roles
from app.schemas.schemas import BudgetCreate, BudgetOut
from app.services.cache import invalidate_analytics_cache

router = APIRouter(prefix="/api/budgets", tags=["Budgets & Alerts"])


async def _get_30d_spend_by_provider(db: AsyncSession) -> dict[BudgetProvider, float]:
    since = date.today() - timedelta(days=29)
    stmt = (
        select(CloudAccount.provider, func.coalesce(func.sum(DailyCost.cost_usd), 0))
        .join(CloudAccount, DailyCost.account_id == CloudAccount.id)
        .where(DailyCost.date >= since)
        .group_by(CloudAccount.provider)
    )
    rows = (await db.execute(stmt)).all()
    aws_spend = 0.0
    azure_spend = 0.0
    for provider, total in rows:
        if provider == CloudProvider.AWS:
            aws_spend = round(float(total), 2)
        elif provider == CloudProvider.AZURE:
            azure_spend = round(float(total), 2)
    return {
        BudgetProvider.AWS: aws_spend,
        BudgetProvider.AZURE: azure_spend,
        BudgetProvider.ALL: round(aws_spend + azure_spend, 2),
    }


def _to_budget_out(b: Budget, spend_map: dict[BudgetProvider, float]) -> BudgetOut:
    spend = spend_map.get(b.provider, 0.0)
    limit_val = float(b.monthly_limit_usd)
    util_pct = round((spend / limit_val) * 100, 1) if limit_val > 0 else 0.0
    return BudgetOut(
        id=b.id,
        name=b.name,
        provider=b.provider,
        monthly_limit_usd=limit_val,
        alert_threshold_pct=b.alert_threshold_pct,
        current_month_spend=spend,
        utilization_pct=util_pct,
        is_alert_triggered=util_pct >= b.alert_threshold_pct,
        created_at=b.created_at,
    )


@router.get("", response_model=list[BudgetOut])
async def list_budgets(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    budgets = (await db.scalars(select(Budget).order_by(Budget.created_at.asc()))).all()
    spend_map = await _get_30d_spend_by_provider(db)
    return [_to_budget_out(b, spend_map) for b in budgets]


@router.post("", response_model=BudgetOut, status_code=status.HTTP_201_CREATED)
async def create_budget(
    payload: BudgetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINOPS_ADMIN)),
):
    budget = Budget(
        name=payload.name,
        provider=payload.provider,
        monthly_limit_usd=payload.monthly_limit_usd,
        alert_threshold_pct=payload.alert_threshold_pct,
    )
    db.add(budget)
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="CREATE_BUDGET",
            target_resource=payload.name,
            details_json={
                "provider": payload.provider.value,
                "monthly_limit_usd": float(payload.monthly_limit_usd),
            },
        )
    )
    await db.commit()
    await db.refresh(budget)
    await invalidate_analytics_cache()

    spend_map = await _get_30d_spend_by_provider(db)
    return _to_budget_out(budget, spend_map)
