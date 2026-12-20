from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from app.models import CloudProvider, ResourceType


@dataclass
class RawCostRecord:
    date: date
    raw_service_name: str
    region: str
    cost_usd: Decimal
    tags: dict[str, Any]


@dataclass
class RawResourceRecord:
    external_resource_id: str
    resource_name: str
    resource_type: ResourceType
    region: str
    avg_cpu_pct: float
    is_attached: bool
    days_idle: int
    monthly_cost_usd: Decimal


class BaseCloudAdapter(ABC):
    def __init__(self, provider: CloudProvider, external_account_id: str, credentials: dict[str, Any] | None = None):
        self.provider = provider
        self.external_account_id = external_account_id
        self.credentials = credentials or {}

    @abstractmethod
    def fetch_daily_costs(self, start_date: date, end_date: date) -> list[RawCostRecord]:
        raise NotImplementedError

    @abstractmethod
    def fetch_resources(self) -> list[RawResourceRecord]:
        raise NotImplementedError

    @abstractmethod
    def execute_action(self, external_resource_id: str, action_type: str) -> dict[str, Any]:
        raise NotImplementedError
