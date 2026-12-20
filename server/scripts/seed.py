import asyncio
import random
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models import (
    ActionType,
    AuditLog,
    Budget,
    BudgetProvider,
    CloudAccount,
    CloudProvider,
    CloudResource,
    DailyCost,
    RecommendationCategory,
    RecommendationStatus,
    ResourceStatus,
    ResourceType,
    SavingsRecommendation,
    ServiceCategory,
    User,
    UserRole,
)

random.seed(42)


async def seed_database() -> None:
    async with AsyncSessionLocal() as db:
        existing_admin = await db.scalar(select(User).where(User.email == "admin@finops.dev"))
        if existing_admin:
            print("Database already seeded. Skipping to avoid duplicates.")
            return

        now = datetime.now(timezone.utc)

        admin_user = User(
            email="admin@finops.dev",
            password_hash=hash_password("Password123!"),
            full_name="Avery Chen (FinOps Admin)",
            role=UserRole.FINOPS_ADMIN,
        )
        engineer_user = User(
            email="engineer@finops.dev",
            password_hash=hash_password("Password123!"),
            full_name="Jordan Patel (Cloud Engineer)",
            role=UserRole.ENGINEER,
        )
        viewer_user = User(
            email="viewer@finops.dev",
            password_hash=hash_password("Password123!"),
            full_name="Sam Rivera (Finance Viewer)",
            role=UserRole.VIEWER,
        )
        db.add_all([admin_user, engineer_user, viewer_user])
        await db.flush()

        aws_account = CloudAccount(
            provider=CloudProvider.AWS,
            account_name="AWS Production",
            external_account_id="123456789012",
            encrypted_credentials=None,
            is_simulator=True,
            last_synced_at=now - timedelta(minutes=12),
        )
        azure_account = CloudAccount(
            provider=CloudProvider.AZURE,
            account_name="Azure Production",
            external_account_id="sub-98a4f2c1-7b22-4d91-a1e0-finops",
            encrypted_credentials=None,
            is_simulator=True,
            last_synced_at=now - timedelta(minutes=12),
        )
        db.add_all([aws_account, azure_account])
        await db.flush()

        today = date.today()
        start_date = today - timedelta(days=179)

        aws_profile = {
            ServiceCategory.COMPUTE: (420.0, "us-east-1"),
            ServiceCategory.DATABASE: (210.0, "us-east-1"),
            ServiceCategory.CONTAINERS: (165.0, "us-west-2"),
            ServiceCategory.STORAGE: (115.0, "us-east-1"),
            ServiceCategory.NETWORKING: (75.0, "us-east-1"),
            ServiceCategory.OTHER: (35.0, "us-west-2"),
        }
        azure_profile = {
            ServiceCategory.COMPUTE: (290.0, "eastus"),
            ServiceCategory.DATABASE: (145.0, "eastus"),
            ServiceCategory.CONTAINERS: (110.0, "westeurope"),
            ServiceCategory.STORAGE: (85.0, "eastus"),
            ServiceCategory.NETWORKING: (50.0, "westeurope"),
            ServiceCategory.OTHER: (25.0, "eastus"),
        }

        cost_rows: list[DailyCost] = []
        for day_offset in range(180):
            current_day = start_date + timedelta(days=day_offset)
            growth_factor = 1.0 + (day_offset / 180.0) * 0.12
            weekend_factor = 0.88 if current_day.weekday() >= 5 else 1.0

            for account, profile, env_tag in [
                (aws_account, aws_profile, "prod-aws"),
                (azure_account, azure_profile, "prod-azure"),
            ]:
                for category, (base_usd, region) in profile.items():
                    jitter = random.uniform(0.92, 1.09)
                    amount = Decimal(str(round(base_usd * growth_factor * weekend_factor * jitter, 2)))
                    cost_rows.append(
                        DailyCost(
                            account_id=account.id,
                            date=current_day,
                            service_category=category,
                            region=region,
                            cost_usd=amount,
                            tags_json={"env": env_tag, "team": "platform"},
                        )
                    )

        db.add_all(cost_rows)

        resource_specs = [
            (aws_account, "i-0a1b2c3d4e001", "analytics-worker-staging-01", ResourceType.EC2, "us-east-1", 1.8, True, 29, 340.00, RecommendationCategory.IDLE_CLEANUP, ActionType.STOP_INSTANCE, "Stop idle EC2 instance (1.8% avg CPU for 29d)", 340.00, False),
            (aws_account, "i-0a1b2c3d4e002", "legacy-etl-runner-02", ResourceType.EC2, "us-west-2", 2.4, True, 24, 285.50, RecommendationCategory.IDLE_CLEANUP, ActionType.STOP_INSTANCE, "Stop idle EC2 instance (2.4% avg CPU for 24d)", 285.50, False),
            (aws_account, "i-0a1b2c3d4e003", "ml-feature-sandbox", ResourceType.EC2, "us-east-1", 3.9, True, 19, 490.00, RecommendationCategory.RIGHT_SIZING, ActionType.RIGHT_SIZE, "Right-size overprovisioned EC2 instance (3.9% CPU)", 245.00, False),
            (aws_account, "i-0a1b2c3d4e004", "qa-loadgen-node-04", ResourceType.EC2, "us-east-1", 0.9, True, 34, 210.00, RecommendationCategory.IDLE_CLEANUP, ActionType.STOP_INSTANCE, "Stop idle QA load generator EC2 instance", 210.00, True),
            (aws_account, "vol-09911aa2201", "orphaned-db-backup-vol-01", ResourceType.EBS_VOLUME, "us-east-1", 0.0, False, 42, 128.00, RecommendationCategory.IDLE_CLEANUP, ActionType.DELETE_VOLUME, "Delete unattached 1TB gp3 EBS volume (42d)", 128.00, False),
            (aws_account, "vol-09911aa2202", "unattached-app-logs-vol", ResourceType.EBS_VOLUME, "us-west-2", 0.0, False, 27, 84.00, RecommendationCategory.IDLE_CLEANUP, ActionType.DELETE_VOLUME, "Delete unattached 600GB EBS volume (27d)", 84.00, False),
            (aws_account, "vol-09911aa2203", "old-k8s-pvc-volume-09", ResourceType.EBS_VOLUME, "us-east-1", 0.0, False, 19, 64.50, RecommendationCategory.IDLE_CLEANUP, ActionType.DELETE_VOLUME, "Delete unattached Kubernetes PVC volume (19d)", 64.50, False),
            (aws_account, "rds-prod-replica-old", "reporting-rds-replica-02", ResourceType.RDS, "us-east-1", 2.1, True, 22, 415.00, RecommendationCategory.RIGHT_SIZING, ActionType.RIGHT_SIZE, "Right-size underutilized RDS read replica", 207.50, False),
            (aws_account, "s3-raw-clickstream-2024", "raw-clickstream-archive-bucket", ResourceType.BLOB_STORAGE, "us-east-1", 0.0, True, 65, 195.00, RecommendationCategory.STORAGE_TIER, ActionType.ARCHIVE_STORAGE, "Move unaccessed S3 data (65d) to Glacier Instant", 136.50, False),
            (aws_account, "s3-ml-checkpoints-old", "ml-training-checkpoints-v1", ResourceType.BLOB_STORAGE, "us-west-2", 0.0, True, 48, 150.00, RecommendationCategory.STORAGE_TIER, ActionType.ARCHIVE_STORAGE, "Archive stale S3 ML checkpoints (48d)", 105.00, True),
            (azure_account, "vm-az-dev-001", "az-staging-api-vm-01", ResourceType.AZURE_VM, "eastus", 1.5, True, 31, 310.00, RecommendationCategory.IDLE_CLEANUP, ActionType.STOP_INSTANCE, "Deallocate idle Azure VM (1.5% avg CPU for 31d)", 310.00, False),
            (azure_account, "vm-az-dev-002", "az-bi-connector-vm-02", ResourceType.AZURE_VM, "westeurope", 3.2, True, 18, 265.00, RecommendationCategory.RIGHT_SIZING, ActionType.RIGHT_SIZE, "Right-size Azure D8s_v5 VM to D4s_v5", 132.50, False),
            (azure_account, "vm-az-dev-003", "az-batch-processor-old", ResourceType.AZURE_VM, "eastus", 0.7, True, 40, 380.00, RecommendationCategory.IDLE_CLEANUP, ActionType.STOP_INSTANCE, "Stop idle Azure batch VM (0.7% CPU for 40d)", 380.00, False),
            (azure_account, "vm-az-dev-004", "az-demo-sandbox-vm", ResourceType.AZURE_VM, "eastus", 1.1, True, 21, 175.00, RecommendationCategory.IDLE_CLEANUP, ActionType.STOP_INSTANCE, "Stop idle Azure demo VM (1.1% CPU for 21d)", 175.00, True),
            (azure_account, "disk-az-unatt-01", "az-orphaned-os-disk-01", ResourceType.EBS_VOLUME, "eastus", 0.0, False, 35, 92.00, RecommendationCategory.IDLE_CLEANUP, ActionType.DELETE_VOLUME, "Delete unattached Azure Managed Disk (35d)", 92.00, False),
            (azure_account, "disk-az-unatt-02", "az-orphaned-data-disk-02", ResourceType.EBS_VOLUME, "westeurope", 0.0, False, 20, 78.00, RecommendationCategory.IDLE_CLEANUP, ActionType.DELETE_VOLUME, "Delete unattached Azure Premium SSD (20d)", 78.00, False),
            (azure_account, "blob-az-cold-01", "az-audit-exports-2024", ResourceType.BLOB_STORAGE, "eastus", 0.0, True, 54, 160.00, RecommendationCategory.STORAGE_TIER, ActionType.ARCHIVE_STORAGE, "Move unaccessed Azure Blob container to Cool/Archive", 112.00, False),
            (azure_account, "blob-az-cold-02", "az-media-transcode-temp", ResourceType.BLOB_STORAGE, "westeurope", 0.0, True, 39, 130.00, RecommendationCategory.STORAGE_TIER, ActionType.ARCHIVE_STORAGE, "Archive unaccessed Azure media temp blobs (39d)", 91.00, False),
        ]

        for spec in resource_specs:
            (
                account, ext_id, name, r_type, region, cpu, attached,
                days_idle, monthly_cost, rec_cat, action, title, savings, is_applied
            ) = spec

            resource = CloudResource(
                account_id=account.id,
                external_resource_id=ext_id,
                resource_name=name,
                resource_type=r_type,
                region=region,
                avg_cpu_pct=cpu,
                is_attached=attached,
                days_idle=days_idle,
                monthly_cost_usd=Decimal(str(monthly_cost)),
                status=ResourceStatus.STOPPED if is_applied else ResourceStatus.ACTIVE,
                last_checked_at=now - timedelta(minutes=10),
            )
            db.add(resource)
            await db.flush()

            rec = SavingsRecommendation(
                resource_id=resource.id,
                category=rec_cat,
                title=title,
                action_type=action,
                estimated_monthly_savings=Decimal(str(savings)),
                status=RecommendationStatus.APPLIED if is_applied else RecommendationStatus.OPEN,
                approved_by=admin_user.id if is_applied else None,
                updated_at=now - timedelta(days=2) if is_applied else now,
            )
            db.add(rec)

            if is_applied:
                db.add(
                    AuditLog(
                        user_id=admin_user.id,
                        action=f"APPLY_{action.value}",
                        target_resource=name,
                        details_json={
                            "provider": account.provider.value,
                            "estimated_monthly_savings_usd": savings,
                            "mode": "SIMULATOR",
                        },
                    )
                )

        db.add_all(
            [
                Budget(
                    name="Total Multi-Cloud Monthly Budget",
                    provider=BudgetProvider.ALL,
                    monthly_limit_usd=Decimal("58000.00"),
                    alert_threshold_pct=80,
                ),
                Budget(
                    name="AWS Production Budget",
                    provider=BudgetProvider.AWS,
                    monthly_limit_usd=Decimal("35000.00"),
                    alert_threshold_pct=80,
                ),
                Budget(
                    name="Azure Production Budget",
                    provider=BudgetProvider.AZURE,
                    monthly_limit_usd=Decimal("24000.00"),
                    alert_threshold_pct=80,
                ),
            ]
        )

        await db.commit()
        print("Seed complete: 3 users, 2 cloud accounts, 180 days of costs, 18 idle resources, 3 budgets.")


if __name__ == "__main__":
    asyncio.run(seed_database())
