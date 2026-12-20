import calendar
from datetime import date


def forecast_end_of_month_spend(
    mtd_spend: float,
    potential_idle_savings: float,
    reference_date: date | None = None,
) -> tuple[float, float]:
    today = reference_date or date.today()
    days_elapsed = max(1, today.day)
    days_in_month = calendar.monthrange(today.year, today.month)[1]

    daily_run_rate = mtd_spend / days_elapsed
    projected_eom = round(daily_run_rate * days_in_month, 2)
    target_eom = round(max(0.0, projected_eom - potential_idle_savings), 2)
    return projected_eom, target_eom
