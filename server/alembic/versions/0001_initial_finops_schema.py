"""initial_finops_schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-20 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("FINOPS_ADMIN", "ENGINEER", "VIEWER", name="user_role_enum"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "cloud_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "provider",
            sa.Enum("AWS", "AZURE", name="cloud_provider_enum"),
            nullable=False,
        ),
        sa.Column("account_name", sa.String(length=150), nullable=False),
        sa.Column("external_account_id", sa.String(length=150), nullable=False),
        sa.Column("encrypted_credentials", sa.Text(), nullable=True),
        sa.Column("is_simulator", sa.Boolean(), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "daily_costs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column(
            "service_category",
            sa.Enum(
                "COMPUTE",
                "STORAGE",
                "DATABASE",
                "CONTAINERS",
                "NETWORKING",
                "OTHER",
                name="service_category_enum",
            ),
            nullable=False,
        ),
        sa.Column("region", sa.String(length=64), nullable=False),
        sa.Column("cost_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("tags_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    )
    op.create_index(
        "ix_daily_costs_date_account_category",
        "daily_costs",
        ["date", "account_id", "service_category"],
        unique=False,
    )

    op.create_table(
        "cloud_resources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("external_resource_id", sa.String(length=150), nullable=False),
        sa.Column("resource_name", sa.String(length=200), nullable=False),
        sa.Column(
            "resource_type",
            sa.Enum(
                "EC2",
                "AZURE_VM",
                "EBS_VOLUME",
                "RDS",
                "BLOB_STORAGE",
                name="resource_type_enum",
            ),
            nullable=False,
        ),
        sa.Column("region", sa.String(length=64), nullable=False),
        sa.Column("avg_cpu_pct", sa.Float(), nullable=False),
        sa.Column("is_attached", sa.Boolean(), nullable=False),
        sa.Column("days_idle", sa.Integer(), nullable=False),
        sa.Column("monthly_cost_usd", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "status",
            sa.Enum("ACTIVE", "STOPPED", "ARCHIVED", name="resource_status_enum"),
            nullable=False,
        ),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "savings_recommendations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "resource_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cloud_resources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "category",
            sa.Enum(
                "IDLE_CLEANUP",
                "RIGHT_SIZING",
                "STORAGE_TIER",
                "COMMITMENT_PLAN",
                name="recommendation_category_enum",
            ),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column(
            "action_type",
            sa.Enum(
                "STOP_INSTANCE",
                "DELETE_VOLUME",
                "RIGHT_SIZE",
                "ARCHIVE_STORAGE",
                name="action_type_enum",
            ),
            nullable=False,
        ),
        sa.Column("estimated_monthly_savings", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "status",
            sa.Enum("OPEN", "APPROVED", "APPLIED", "DISMISSED", name="recommendation_status_enum"),
            nullable=False,
        ),
        sa.Column(
            "approved_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_recommendations_status_savings_desc",
        "savings_recommendations",
        ["status", sa.text("estimated_monthly_savings DESC")],
        unique=False,
    )

    op.create_table(
        "budgets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column(
            "provider",
            sa.Enum("ALL", "AWS", "AZURE", name="budget_provider_enum"),
            nullable=False,
        ),
        sa.Column("monthly_limit_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("alert_threshold_pct", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("target_resource", sa.String(length=200), nullable=False),
        sa.Column("details_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("budgets")
    op.drop_index("ix_recommendations_status_savings_desc", table_name="savings_recommendations")
    op.drop_table("savings_recommendations")
    op.drop_table("cloud_resources")
    op.drop_index("ix_daily_costs_date_account_category", table_name="daily_costs")
    op.drop_table("daily_costs")
    op.drop_table("cloud_accounts")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
