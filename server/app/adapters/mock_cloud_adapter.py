import random
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from app.adapters.base_adapter import BaseCloudAdapter, RawCostRecord, RawResourceRecord
from app.models import CloudProvider, ResourceType


class MockCloudAdapter(BaseCloudAdapter):
    def fetch_daily_costs(self, start_date: date, end_date: date) -> list[RawCostRecord]:
        records: list[RawCostRecord] = []
        if self.provider == CloudProvider.AWS:
            services = [
                ("Amazon EC2", "us-east-1", 435.0),
                ("Amazon RDS", "us-east-1", 215.0),
                ("Amazon EKS", "us-west-2", 170.0),
                ("Amazon S3", "us-east-1", 118.0),
                ("AWS Data Transfer", "us-east-1", 78.0),
            ]
        else:
            services = [
                ("Virtual Machines", "eastus", 295.0),
                ("Azure SQL", "eastus", 150.0),
                ("Azure Kubernetes Service", "westeurope", 115.0),
                ("Blob Storage", "eastus", 88.0),
                ("Virtual Network", "westeurope", 52.0),
            ]

        current = start_date
        while current <= end_date:
            for svc_name, region, base_usd in services:
                amount = Decimal(str(round(base_usd * random.uniform(0.93, 1.08), 2)))
                records.append(
                    RawCostRecord(
                        date=current,
                        raw_service_name=svc_name,
                        region=region,
                        cost_usd=amount,
                        tags={"source": "simulator", "provider": self.provider.value},
                    )
                )
            current += timedelta(days=1)
        return records

    def fetch_resources(self) -> list[RawResourceRecord]:
        suffix = random.randint(100, 999)
        if self.provider == CloudProvider.AWS:
            return [
                RawResourceRecord(
                    external_resource_id=f"i-sim-aws-{suffix}",
                    resource_name=f"aws-dev-worker-{suffix}",
                    resource_type=ResourceType.EC2,
                    region="us-east-1",
                    avg_cpu_pct=round(random.uniform(0.8, 3.5), 1),
                    is_attached=True,
                    days_idle=random.randint(15, 32),
                    monthly_cost_usd=Decimal("245.00"),
                ),
                RawResourceRecord(
                    external_resource_id=f"vol-sim-aws-{suffix}",
                    resource_name=f"aws-orphaned-ebs-{suffix}",
                    resource_type=ResourceType.EBS_VOLUME,
                    region="us-west-2",
                    avg_cpu_pct=0.0,
                    is_attached=False,
                    days_idle=random.randint(16, 40),
                    monthly_cost_usd=Decimal("76.00"),
                ),
            ]
        return [
            RawResourceRecord(
                external_resource_id=f"vm-sim-az-{suffix}",
                resource_name=f"az-staging-vm-{suffix}",
                resource_type=ResourceType.AZURE_VM,
                region="eastus",
                avg_cpu_pct=round(random.uniform(1.0, 4.1), 1),
                is_attached=True,
                days_idle=random.randint(15, 28),
                monthly_cost_usd=Decimal("215.00"),
            ),
            RawResourceRecord(
                external_resource_id=f"blob-sim-az-{suffix}",
                resource_name=f"az-cold-archive-{suffix}",
                resource_type=ResourceType.BLOB_STORAGE,
                region="westeurope",
                avg_cpu_pct=0.0,
                is_attached=True,
                days_idle=random.randint(32, 60),
                monthly_cost_usd=Decimal("110.00"),
            ),
        ]

    def execute_action(self, external_resource_id: str, action_type: str) -> dict[str, Any]:
        return {
            "executed": True,
            "mode": "SIMULATOR",
            "provider": self.provider.value,
            "external_resource_id": external_resource_id,
            "action_type": action_type,
        }
