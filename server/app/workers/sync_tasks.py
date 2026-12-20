import asyncio
import uuid
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import select

from app.adapters.factory import get_cloud_adapter
from app.core.database import AsyncSessionLocal, engine
from app.models import (
    CloudAccount,
    CloudResource,
    DailyCost,
    RecommendationStatus,
    ResourceStatus,
    SavingsRecommendation,
)
from app.services.cache import invalidate_analytics_cache
from app.services.cost_normalizer import normalize_service_category
from app.services.idle_detector import evaluate_resource_for_waste
from app.workers.celery_app import celery_app


async def sync_single_account(account_id: uuid.UUID) -> tuple[int, int]:
    async with AsyncSessionLocal() as db:
        account = await db.get(CloudAccount, account_id)
        if not account:
            return 0, 0

        adapter = get_cloud_adapter(account)
        today = date.today()
        raw_costs = await asyncio.to_thread(adapter.fetch_daily_costs, today - timedelta(days=1), today)

        for raw in raw_costs:
            category = normalize_service_category(account.provider, raw.raw_service_name)
            existing_cost = await db.scalar(
                select(DailyCost).where(
                    DailyCost.account_id == account.id,
                    DailyCost.date == raw.date,
                    DailyCost.service_category == category,
                    DailyCost.region == raw.region,
                )
            )
            if existing_cost:
                existing_cost.cost_usd = raw.cost_usd
                existing_cost.tags_json = raw.tags
            else:
                db.add(
                    DailyCost(
                        account_id=account.id,
                        date=raw.date,
                        service_category=category,
                        region=raw.region,
                        cost_usd=raw.cost_usd,
                        tags_json=raw.tags,
                    )
                )

        raw_resources = await asyncio.to_thread(adapter.fetch_resources)
        new_recs = 0
        for raw_res in raw_resources:
            existing = await db.scalar(
                select(CloudResource).where(
                    CloudResource.account_id == account.id,
                    CloudResource.external_resource_id == raw_res.external_resource_id,
                )
            )
            if not existing:
                resource = CloudResource(
                    account_id=account.id,
                    external_resource_id=raw_res.external_resource_id,
                    resource_name=raw_res.resource_name,
                    resource_type=raw_res.resource_type,
                    region=raw_res.region,
                    avg_cpu_pct=raw_res.avg_cpu_pct,
                    is_attached=raw_res.is_attached,
                    days_idle=raw_res.days_idle,
                    monthly_cost_usd=raw_res.monthly_cost_usd,
                    status=ResourceStatus.ACTIVE,
                )
                db.add(resource)
                await db.flush()

                detected = evaluate_resource_for_waste(
                    resource_type=resource.resource_type,
                    resource_name=resource.resource_name,
                    avg_cpu_pct=resource.avg_cpu_pct,
                    is_attached=resource.is_attached,
                    days_idle=resource.days_idle,
                    monthly_cost_usd=resource.monthly_cost_usd,
                )
                if detected:
                    db.add(
                        SavingsRecommendation(
                            resource_id=resource.id,
                            category=detected.category,
                            title=detected.title,
                            action_type=detected.action_type,
                            estimated_monthly_savings=detected.estimated_monthly_savings,
                            status=RecommendationStatus.OPEN,
                        )
                    )
                    new_recs += 1

        account.last_synced_at = datetime.now(timezone.utc)
        await db.commit()
        await invalidate_analytics_cache()
        return len(raw_costs), new_recs


async def _run_and_dispose(coro):
    try:
        return await coro
    finally:
        await engine.dispose()


@celery_app.task(name="app.workers.sync_tasks.sync_account_task")
def sync_account_task(account_id: str) -> dict:
    costs, recs = asyncio.run(_run_and_dispose(sync_single_account(uuid.UUID(account_id))))
    return {"account_id": account_id, "costs_synced": costs, "new_recommendations": recs}


@celery_app.task(name="app.workers.sync_tasks.sync_all_accounts_task")
def sync_all_accounts_task() -> dict:
    async def _run_all() -> int:
        async with AsyncSessionLocal() as db:
            ids = (await db.scalars(select(CloudAccount.id))).all()
        for acc_id in ids:
            await sync_single_account(acc_id)
        return len(ids)

    count = asyncio.run(_run_and_dispose(_run_all()))
    return {"accounts_synced": count}
