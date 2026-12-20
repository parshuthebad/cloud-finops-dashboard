import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import encrypt_credentials
from app.models import AuditLog, CloudAccount, User, UserRole
from app.routers.deps import get_current_user, require_roles
from app.schemas.schemas import CloudAccountCreate, CloudAccountOut, SyncResponse
from app.workers.sync_tasks import sync_single_account

router = APIRouter(prefix="/api/accounts", tags=["Cloud Accounts"])


@router.get("", response_model=list[CloudAccountOut])
async def list_accounts(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.scalars(select(CloudAccount).order_by(CloudAccount.created_at.asc()))
    return list(result.all())


@router.post("", response_model=CloudAccountOut, status_code=status.HTTP_201_CREATED)
async def create_account(
    payload: CloudAccountCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINOPS_ADMIN, UserRole.ENGINEER)),
):
    encrypted = encrypt_credentials(json.dumps(payload.credentials)) if payload.credentials else None
    account = CloudAccount(
        provider=payload.provider,
        account_name=payload.account_name,
        external_account_id=payload.external_account_id,
        encrypted_credentials=encrypted,
        is_simulator=payload.is_simulator,
    )
    db.add(account)
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="CONNECT_CLOUD_ACCOUNT",
            target_resource=payload.account_name,
            details_json={"provider": payload.provider.value, "is_simulator": payload.is_simulator},
        )
    )
    await db.commit()
    await db.refresh(account)
    return account


@router.post("/{account_id}/sync", response_model=SyncResponse)
async def sync_account(
    account_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINOPS_ADMIN, UserRole.ENGINEER)),
):
    account = await db.get(CloudAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Cloud account not found")

    costs_synced, new_recs = await sync_single_account(account_id)
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="SYNC_CLOUD_ACCOUNT",
            target_resource=account.account_name,
            details_json={"costs_synced": costs_synced, "new_recommendations": new_recs},
        )
    )
    await db.commit()

    return SyncResponse(
        account_id=account_id,
        status="completed",
        records_synced=costs_synced,
        new_recommendations=new_recs,
        message=f"Synced {costs_synced} cost records and detected {new_recs} new savings opportunities.",
    )
