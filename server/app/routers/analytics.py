from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import (
    Budget,
    BudgetProvider,
    CloudAccount,
    DailyCost,
    RecommendationStatus,
    SavingsRecommendation,
    User,
)
from app.routers.deps import get_current_user
from app.schemas.schemas import BreakdownItem, OverviewResponse, TrendPoint
from app.services.cache import get_cached_json, set_cached_json
from app.services.forecast_service import forecast_end_of_month_spend
from app.services.idle_detector import calculate_efficiency_score
from app.services.live_pricing_service import get_live_cloud_vm_rates

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Forecasting"])


@router.get("/overview", response_model=OverviewResponse)
async def get_overview(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cache_key = "finops:analytics:overview"
    cached = await get_cached_json(cache_key)
    if cached:
        return cached

    today = date.today()
    last_30_start = today - timedelta(days=29)
    prev_30_start = today - timedelta(days=59)
    prev_30_end = today - timedelta(days=30)
    month_start = today.replace(day=1)

    current_30d = float(
        await db.scalar(select(func.coalesce(func.sum(DailyCost.cost_usd), 0)).where(DailyCost.date >= last_30_start))
    )
    prev_30d = float(
        await db.scalar(
            select(func.coalesce(func.sum(DailyCost.cost_usd), 0)).where(
                DailyCost.date >= prev_30_start, DailyCost.date <= prev_30_end
            )
        )
    )
    mtd_spend = float(
        await db.scalar(select(func.coalesce(func.sum(DailyCost.cost_usd), 0)).where(DailyCost.date >= month_start))
    )

    mom_change = round(((current_30d - prev_30d) / prev_30d) * 100, 1) if prev_30d > 0 else 0.0

    realized_savings = float(
        await db.scalar(
            select(func.coalesce(func.sum(SavingsRecommendation.estimated_monthly_savings), 0)).where(
                SavingsRecommendation.status == RecommendationStatus.APPLIED
            )
        )
    )
    potential_savings = float(
        await db.scalar(
            select(func.coalesce(func.sum(SavingsRecommendation.estimated_monthly_savings), 0)).where(
                SavingsRecommendation.status == RecommendationStatus.OPEN
            )
        )
    )

    efficiency_score = calculate_efficiency_score(current_30d, potential_savings)
    projected_eom, target_eom = forecast_end_of_month_spend(mtd_spend, potential_savings, today)

    result = OverviewResponse(
        total_monthly_spend=round(current_30d, 2),
        mom_change_pct=mom_change,
        realized_savings_mtd=round(realized_savings, 2),
        potential_idle_savings=round(potential_savings, 2),
        finops_efficiency_score=efficiency_score,
        projected_eom_spend=projected_eom,
        target_eom_spend=target_eom,
    ).model_dump()

    await set_cached_json(cache_key, result)
    return result


@router.get("/trends", response_model=list[TrendPoint])
async def get_trends(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cache_key = "finops:analytics:trends"
    cached = await get_cached_json(cache_key)
    if cached:
        return cached

    month_expr = func.to_char(DailyCost.date, "YYYY-MM")
    stmt = (
        select(month_expr.label("period"), CloudAccount.provider, func.sum(DailyCost.cost_usd).label("total"))
        .join(CloudAccount, DailyCost.account_id == CloudAccount.id)
        .group_by(month_expr, CloudAccount.provider)
        .order_by(month_expr.asc())
    )
    rows = (await db.execute(stmt)).all()

    total_budget = float(
        await db.scalar(
            select(func.coalesce(func.sum(Budget.monthly_limit_usd), 58000)).where(
                Budget.provider == BudgetProvider.ALL
            )
        )
    )

    buckets: dict[str, dict[str, float]] = {}
    for period, provider, total in rows:
        buckets.setdefault(period, {"AWS": 0.0, "AZURE": 0.0})
        buckets[period][provider.value] = round(float(total), 2)

    points: list[dict] = []
    periods = sorted(buckets.keys())
    for idx, period in enumerate(periods):
        aws_val = buckets[period]["AWS"]
        az_val = buckets[period]["AZURE"]
        tot_val = round(aws_val + az_val, 2)
        projected = None
        if idx == len(periods) - 1:
            projected, _ = forecast_end_of_month_spend(tot_val, 0.0)
        points.append(
            TrendPoint(
                period=period,
                aws_spend=aws_val,
                azure_spend=az_val,
                total_spend=tot_val,
                budget_limit=round(total_budget, 2),
                projected_spend=projected,
            ).model_dump()
        )

    await set_cached_json(cache_key, points)
    return points


@router.get("/breakdown", response_model=list[BreakdownItem])
async def get_breakdown(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cache_key = "finops:analytics:breakdown"
    cached = await get_cached_json(cache_key)
    if cached:
        return cached

    since = date.today() - timedelta(days=29)
    stmt = (
        select(
            CloudAccount.provider,
            DailyCost.service_category,
            func.sum(DailyCost.cost_usd).label("total"),
        )
        .join(CloudAccount, DailyCost.account_id == CloudAccount.id)
        .where(DailyCost.date >= since)
        .group_by(CloudAccount.provider, DailyCost.service_category)
        .order_by(func.sum(DailyCost.cost_usd).desc())
    )
    rows = (await db.execute(stmt)).all()
    grand_total = sum(float(r.total) for r in rows) or 1.0

    items = [
        BreakdownItem(
            provider=r.provider.value,
            service_category=r.service_category,
            total_cost_usd=round(float(r.total), 2),
            share_pct=round((float(r.total) / grand_total) * 100, 1),
        ).model_dump()
        for r in rows
    ]
    await set_cached_json(cache_key, items)
    return items


@router.get("/live-pricing")
async def live_pricing(_: User = Depends(get_current_user)):
    return await get_live_cloud_vm_rates()
