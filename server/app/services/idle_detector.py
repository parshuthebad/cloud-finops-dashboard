from dataclasses import dataclass
from decimal import Decimal

from app.models import ActionType, RecommendationCategory, ResourceType


@dataclass
class DetectedRecommendation:
    category: RecommendationCategory
    action_type: ActionType
    title: str
    estimated_monthly_savings: Decimal


def evaluate_resource_for_waste(
    resource_type: ResourceType,
    resource_name: str,
    avg_cpu_pct: float,
    is_attached: bool,
    days_idle: int,
    monthly_cost_usd: Decimal,
) -> DetectedRecommendation | None:
    if resource_type in (ResourceType.EC2, ResourceType.AZURE_VM):
        if avg_cpu_pct < 5.0 and days_idle >= 14:
            if avg_cpu_pct < 2.5:
                return DetectedRecommendation(
                    category=RecommendationCategory.IDLE_CLEANUP,
                    action_type=ActionType.STOP_INSTANCE,
                    title=f"Stop idle {resource_type.value} '{resource_name}' ({avg_cpu_pct}% CPU for {days_idle}d)",
                    estimated_monthly_savings=monthly_cost_usd.quantize(Decimal("0.01")),
                )
            return DetectedRecommendation(
                category=RecommendationCategory.RIGHT_SIZING,
                action_type=ActionType.RIGHT_SIZE,
                title=f"Right-size underutilized {resource_type.value} '{resource_name}' ({avg_cpu_pct}% CPU for {days_idle}d)",
                estimated_monthly_savings=(monthly_cost_usd * Decimal("0.50")).quantize(Decimal("0.01")),
            )

    if resource_type == ResourceType.EBS_VOLUME and not is_attached and days_idle >= 14:
        return DetectedRecommendation(
            category=RecommendationCategory.IDLE_CLEANUP,
            action_type=ActionType.DELETE_VOLUME,
            title=f"Delete unattached volume '{resource_name}' (unattached for {days_idle}d)",
            estimated_monthly_savings=monthly_cost_usd.quantize(Decimal("0.01")),
        )

    if resource_type == ResourceType.BLOB_STORAGE and days_idle >= 30:
        return DetectedRecommendation(
            category=RecommendationCategory.STORAGE_TIER,
            action_type=ActionType.ARCHIVE_STORAGE,
            title=f"Archive unaccessed storage '{resource_name}' ({days_idle}d without access)",
            estimated_monthly_savings=(monthly_cost_usd * Decimal("0.70")).quantize(Decimal("0.01")),
        )

    return None


def calculate_efficiency_score(total_monthly_spend: float, potential_idle_savings: float) -> float:
    if total_monthly_spend <= 0:
        return 100.0
    raw = (1.0 - (potential_idle_savings / total_monthly_spend)) * 100.0
    return round(max(0.0, min(100.0, raw)), 1)
