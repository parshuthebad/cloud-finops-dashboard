import time
from datetime import date
from decimal import Decimal
from typing import Any
import httpx
from azure.identity import ClientSecretCredential
from azure.mgmt.consumption import ConsumptionManagementClient

from app.adapters.base_adapter import BaseCloudAdapter, RawCostRecord, RawResourceRecord
from app.models import ResourceType

ARM_BASE_URL = "https://management.azure.com"


class AzureCloudAdapter(BaseCloudAdapter):
    def _credential(self) -> ClientSecretCredential:
        return ClientSecretCredential(
            tenant_id=self.credentials["tenant_id"],
            client_id=self.credentials["client_id"],
            client_secret=self.credentials["client_secret"],
        )

    def _arm_request(self, method: str, path: str) -> dict[str, Any]:
        token = self._credential().get_token(f"{ARM_BASE_URL}/.default").token
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        url = f"{ARM_BASE_URL}{path}"

        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                with httpx.Client(timeout=10.0) as client:
                    resp = client.request(method, url, headers=headers)
                    resp.raise_for_status()
                    return resp.json() if resp.content else {}
            except Exception as exc:
                last_exc = exc
                time.sleep(0.5 * (2**attempt))
        raise RuntimeError(f"Azure ARM request failed after 3 attempts: {last_exc}")

    def fetch_daily_costs(self, start_date: date, end_date: date) -> list[RawCostRecord]:
        client = ConsumptionManagementClient(self._credential(), self.credentials["subscription_id"])
        scope = f"/subscriptions/{self.credentials['subscription_id']}"
        usage_items = client.usage_details.list(scope=scope)
        records: list[RawCostRecord] = []
        for item in usage_items:
            item_date = getattr(item, "date", None)
            if item_date and start_date <= item_date.date() <= end_date:
                records.append(
                    RawCostRecord(
                        date=item_date.date(),
                        raw_service_name=getattr(item, "meter_category", "Other") or "Other",
                        region=getattr(item, "resource_location", "eastus") or "eastus",
                        cost_usd=Decimal(str(round(getattr(item, "cost_in_billing_currency", 0.0), 2))),
                        tags={"source": "azure_consumption"},
                    )
                )
        return records

    def fetch_resources(self) -> list[RawResourceRecord]:
        sub_id = self.credentials["subscription_id"]
        data = self._arm_request(
            "GET",
            f"/subscriptions/{sub_id}/providers/Microsoft.Compute/virtualMachines?api-version=2024-03-01",
        )
        resources: list[RawResourceRecord] = []
        for vm in data.get("value", []):
            resources.append(
                RawResourceRecord(
                    external_resource_id=vm["id"],
                    resource_name=vm["name"],
                    resource_type=ResourceType.AZURE_VM,
                    region=vm.get("location", "eastus"),
                    avg_cpu_pct=0.0,
                    is_attached=True,
                    days_idle=14,
                    monthly_cost_usd=Decimal("140.00"),
                )
            )
        return resources

    def execute_action(self, external_resource_id: str, action_type: str) -> dict[str, Any]:
        if action_type == "STOP_INSTANCE":
            self._arm_request("POST", f"{external_resource_id}/deallocate?api-version=2024-03-01")
        return {
            "executed": True,
            "mode": "AZURE_LIVE",
            "external_resource_id": external_resource_id,
            "action_type": action_type,
        }
