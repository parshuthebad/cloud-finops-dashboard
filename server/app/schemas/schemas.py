import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import (
    ActionType,
    BudgetProvider,
    CloudProvider,
    RecommendationCategory,
    RecommendationStatus,
    ResourceStatus,
    ResourceType,
    ServiceCategory,
    UserRole,
)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: UserRole


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class CloudAccountCreate(BaseModel):
    provider: CloudProvider
    account_name: str = Field(..., min_length=2, max_length=150)
    external_account_id: str = Field(..., min_length=2, max_length=150)
    is_simulator: bool = True
    credentials: dict[str, Any] | None = None


class CloudAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    provider: CloudProvider
    account_name: str
    external_account_id: str
    is_simulator: bool
    last_synced_at: datetime | None
    created_at: datetime


class SyncResponse(BaseModel):
    account_id: uuid.UUID
    status: str
    records_synced: int
    new_recommendations: int
    message: str


class OverviewResponse(BaseModel):
    total_monthly_spend: float
    mom_change_pct: float
    realized_savings_mtd: float
    potential_idle_savings: float
    finops_efficiency_score: float
    projected_eom_spend: float
    target_eom_spend: float


class TrendPoint(BaseModel):
    period: str
    aws_spend: float
    azure_spend: float
    total_spend: float
    budget_limit: float
    projected_spend: float | None = None


class BreakdownItem(BaseModel):
    provider: str
    service_category: ServiceCategory
    total_cost_usd: float
    share_pct: float


class RecommendationOut(BaseModel):
    id: uuid.UUID
    resource_id: uuid.UUID
    provider: CloudProvider
    account_name: str
    resource_name: str
    resource_type: ResourceType
    region: str
    avg_cpu_pct: float
    is_attached: bool
    days_idle: int
    monthly_cost_usd: float
    resource_status: ResourceStatus
    category: RecommendationCategory
    title: str
    action_type: ActionType
    estimated_monthly_savings: float
    status: RecommendationStatus
    updated_at: datetime


class DismissRequest(BaseModel):
    reason: str = Field(default="Acknowledged by engineering team", max_length=300)


class BudgetCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    provider: BudgetProvider = BudgetProvider.ALL
    monthly_limit_usd: Decimal = Field(..., gt=0)
    alert_threshold_pct: int = Field(default=80, ge=1, le=100)


class BudgetOut(BaseModel):
    id: uuid.UUID
    name: str
    provider: BudgetProvider
    monthly_limit_usd: float
    alert_threshold_pct: int
    current_month_spend: float
    utilization_pct: float
    is_alert_triggered: bool
    created_at: datetime


class AuditLogOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    actor_name: str
    actor_email: EmailStr
    action: str
    target_resource: str
    details_json: dict[str, Any]
    created_at: datetime
