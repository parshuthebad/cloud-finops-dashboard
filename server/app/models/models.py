import enum
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    desc,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    FINOPS_ADMIN = "FINOPS_ADMIN"
    ENGINEER = "ENGINEER"
    VIEWER = "VIEWER"


class CloudProvider(str, enum.Enum):
    AWS = "AWS"
    AZURE = "AZURE"


class BudgetProvider(str, enum.Enum):
    ALL = "ALL"
    AWS = "AWS"
    AZURE = "AZURE"


class ServiceCategory(str, enum.Enum):
    COMPUTE = "COMPUTE"
    STORAGE = "STORAGE"
    DATABASE = "DATABASE"
    CONTAINERS = "CONTAINERS"
    NETWORKING = "NETWORKING"
    OTHER = "OTHER"


class ResourceType(str, enum.Enum):
    EC2 = "EC2"
    AZURE_VM = "AZURE_VM"
    EBS_VOLUME = "EBS_VOLUME"
    RDS = "RDS"
    BLOB_STORAGE = "BLOB_STORAGE"


class ResourceStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    STOPPED = "STOPPED"
    ARCHIVED = "ARCHIVED"


class RecommendationCategory(str, enum.Enum):
    IDLE_CLEANUP = "IDLE_CLEANUP"
    RIGHT_SIZING = "RIGHT_SIZING"
    STORAGE_TIER = "STORAGE_TIER"
    COMMITMENT_PLAN = "COMMITMENT_PLAN"


class ActionType(str, enum.Enum):
    STOP_INSTANCE = "STOP_INSTANCE"
    DELETE_VOLUME = "DELETE_VOLUME"
    RIGHT_SIZE = "RIGHT_SIZE"
    ARCHIVE_STORAGE = "ARCHIVE_STORAGE"


class RecommendationStatus(str, enum.Enum):
    OPEN = "OPEN"
    APPROVED = "APPROVED"
    APPLIED = "APPLIED"
    DISMISSED = "DISMISSED"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role_enum"),
        nullable=False,
        default=UserRole.VIEWER,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")


class CloudAccount(Base):
    __tablename__ = "cloud_accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider: Mapped[CloudProvider] = mapped_column(
        SAEnum(CloudProvider, name="cloud_provider_enum"),
        nullable=False,
    )
    account_name: Mapped[str] = mapped_column(String(150), nullable=False)
    external_account_id: Mapped[str] = mapped_column(String(150), nullable=False)
    encrypted_credentials: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_simulator: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    daily_costs: Mapped[list["DailyCost"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    resources: Mapped[list["CloudResource"]] = relationship(back_populates="account", cascade="all, delete-orphan")


class DailyCost(Base):
    __tablename__ = "daily_costs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
        nullable=False,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)
    service_category: Mapped[ServiceCategory] = mapped_column(
        SAEnum(ServiceCategory, name="service_category_enum"),
        nullable=False,
    )
    region: Mapped[str] = mapped_column(String(64), nullable=False)
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tags_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    account: Mapped["CloudAccount"] = relationship(back_populates="daily_costs")

    __table_args__ = (
        Index("ix_daily_costs_date_account_category", "date", "account_id", "service_category"),
    )


class CloudResource(Base):
    __tablename__ = "cloud_resources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
        nullable=False,
    )
    external_resource_id: Mapped[str] = mapped_column(String(150), nullable=False)
    resource_name: Mapped[str] = mapped_column(String(200), nullable=False)
    resource_type: Mapped[ResourceType] = mapped_column(
        SAEnum(ResourceType, name="resource_type_enum"),
        nullable=False,
    )
    region: Mapped[str] = mapped_column(String(64), nullable=False)
    avg_cpu_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_attached: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    days_idle: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    monthly_cost_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[ResourceStatus] = mapped_column(
        SAEnum(ResourceStatus, name="resource_status_enum"),
        nullable=False,
        default=ResourceStatus.ACTIVE,
    )
    last_checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    account: Mapped["CloudAccount"] = relationship(back_populates="resources")
    recommendations: Mapped[list["SavingsRecommendation"]] = relationship(
        back_populates="resource",
        cascade="all, delete-orphan",
    )


class SavingsRecommendation(Base):
    __tablename__ = "savings_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resource_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cloud_resources.id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[RecommendationCategory] = mapped_column(
        SAEnum(RecommendationCategory, name="recommendation_category_enum"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    action_type: Mapped[ActionType] = mapped_column(
        SAEnum(ActionType, name="action_type_enum"),
        nullable=False,
    )
    estimated_monthly_savings: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[RecommendationStatus] = mapped_column(
        SAEnum(RecommendationStatus, name="recommendation_status_enum"),
        nullable=False,
        default=RecommendationStatus.OPEN,
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    resource: Mapped["CloudResource"] = relationship(back_populates="recommendations")
    approver: Mapped["User | None"] = relationship()

    __table_args__ = (
        Index(
            "ix_recommendations_status_savings_desc",
            "status",
            desc("estimated_monthly_savings"),
        ),
    )


class Budget(Base):
    __tablename__ = "budgets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    provider: Mapped[BudgetProvider] = mapped_column(
        SAEnum(BudgetProvider, name="budget_provider_enum"),
        nullable=False,
        default=BudgetProvider.ALL,
    )
    monthly_limit_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    alert_threshold_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=80)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_resource: Mapped[str] = mapped_column(String(200), nullable=False)
    details_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="audit_logs")
