from datetime import date, timedelta
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import CloudAccount, DailyCost, User
from app.routers.deps import get_current_user
from app.services.report_exporter import generate_finops_csv

router = APIRouter(prefix="/api/exports", tags=["Exports"])


@router.get("/csv")
async def export_costs_csv(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    since = date.today() - timedelta(days=29)
    stmt = (
        select(DailyCost, CloudAccount)
        .join(CloudAccount, DailyCost.account_id == CloudAccount.id)
        .where(DailyCost.date >= since)
        .order_by(DailyCost.date.desc())
    )
    rows = (await db.execute(stmt)).all()
    csv_data = generate_finops_csv(
        {
            "date": cost.date.isoformat(),
            "provider": acc.provider.value,
            "account_name": acc.account_name,
            "service_category": cost.service_category.value,
            "region": cost.region,
            "cost_usd": f"{cost.cost_usd:.2f}",
        }
        for cost, acc in rows
    )
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=finops_cost_report.csv"},
    )
