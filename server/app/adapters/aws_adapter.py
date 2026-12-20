from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
import boto3
from botocore.config import Config

from app.adapters.base_adapter import BaseCloudAdapter, RawCostRecord, RawResourceRecord
from app.models import ResourceType

AWS_BOTO_CONFIG = Config(
    connect_timeout=5,
    read_timeout=10,
    retries={"max_attempts": 3, "mode": "standard"},
)


class AWSCloudAdapter(BaseCloudAdapter):
    def _client(self, service_name: str):
        return boto3.client(
            service_name,
            aws_access_key_id=self.credentials.get("aws_access_key_id"),
            aws_secret_access_key=self.credentials.get("aws_secret_access_key"),
            region_name=self.credentials.get("region", "us-east-1"),
            config=AWS_BOTO_CONFIG,
        )

    def fetch_daily_costs(self, start_date: date, end_date: date) -> list[RawCostRecord]:
        ce = self._client("ce")
        response = ce.get_cost_and_usage(
            TimePeriod={
                "Start": start_date.isoformat(),
                "End": (end_date + timedelta(days=1)).isoformat(),
            },
            Granularity="DAILY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
        )
        records: list[RawCostRecord] = []
        for day_block in response.get("ResultsByTime", []):
            day = date.fromisoformat(day_block["TimePeriod"]["Start"])
            for group in day_block.get("Groups", []):
                svc = group["Keys"][0]
                amount = Decimal(group["Metrics"]["UnblendedCost"]["Amount"]).quantize(Decimal("0.01"))
                if amount > 0:
                    records.append(
                        RawCostRecord(
                            date=day,
                            raw_service_name=svc,
                            region=self.credentials.get("region", "us-east-1"),
                            cost_usd=amount,
                            tags={"source": "aws_ce"},
                        )
                    )
        return records

    def _get_ec2_avg_cpu(self, cw_client, instance_id: str) -> float:
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(days=14)
        metrics = cw_client.get_metric_statistics(
            Namespace="AWS/EC2",
            MetricName="CPUUtilization",
            Dimensions=[{"Name": "InstanceId", "Value": instance_id}],
            StartTime=start_time,
            EndTime=end_time,
            Period=86400,
            Statistics=["Average"],
        )
        points = metrics.get("Datapoints", [])
        if not points:
            return 0.0
        return round(sum(p["Average"] for p in points) / len(points), 2)

    def fetch_resources(self) -> list[RawResourceRecord]:
        ec2 = self._client("ec2")
        cw = self._client("cloudwatch")
        region = self.credentials.get("region", "us-east-1")
        resources: list[RawResourceRecord] = []

        reservations = ec2.describe_instances(
            Filters=[{"Name": "instance-state-name", "Values": ["running"]}]
        ).get("Reservations", [])
        for res in reservations:
            for inst in res.get("Instances", []):
                inst_id = inst["InstanceId"]
                tags = {t["Key"]: t["Value"] for t in inst.get("Tags", [])}
                avg_cpu = self._get_ec2_avg_cpu(cw, inst_id)
                resources.append(
                    RawResourceRecord(
                        external_resource_id=inst_id,
                        resource_name=tags.get("Name", inst_id),
                        resource_type=ResourceType.EC2,
                        region=region,
                        avg_cpu_pct=avg_cpu,
                        is_attached=True,
                        days_idle=14 if avg_cpu < 5.0 else 0,
                        monthly_cost_usd=Decimal("120.00"),
                    )
                )

        volumes = ec2.describe_volumes(
            Filters=[{"Name": "status", "Values": ["available"]}]
        ).get("Volumes", [])
        for vol in volumes:
            size_gb = vol.get("Size", 100)
            resources.append(
                RawResourceRecord(
                    external_resource_id=vol["VolumeId"],
                    resource_name=vol["VolumeId"],
                    resource_type=ResourceType.EBS_VOLUME,
                    region=region,
                    avg_cpu_pct=0.0,
                    is_attached=False,
                    days_idle=14,
                    monthly_cost_usd=Decimal(str(round(size_gb * 0.08, 2))),
                )
            )
        return resources

    def execute_action(self, external_resource_id: str, action_type: str) -> dict[str, Any]:
        ec2 = self._client("ec2")
        if action_type == "STOP_INSTANCE":
            ec2.stop_instances(InstanceIds=[external_resource_id])
        elif action_type == "DELETE_VOLUME":
            ec2.delete_volume(VolumeId=external_resource_id)
        return {
            "executed": True,
            "mode": "AWS_LIVE",
            "external_resource_id": external_resource_id,
            "action_type": action_type,
        }
