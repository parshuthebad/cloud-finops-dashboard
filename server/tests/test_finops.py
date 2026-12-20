import uuid
from datetime import date
from decimal import Decimal
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import decrypt_credentials, encrypt_credentials
from app.main import app
from app.models import (
    ActionType,
    AuditLog,
    CloudProvider,
    CloudResource,
    RecommendationStatus,
    ResourceStatus,
    ResourceType,
    SavingsRecommendation,
    ServiceCategory,
)
from app.services.cost_normalizer import normalize_service_category
from app.services.forecast_service import forecast_end_of_month_spend
from app.services.idle_detector import calculate_efficiency_score, evaluate_resource_for_waste
from app.services.report_exporter import generate_finops_csv


def test_normalize_aws_and_azure_services_to_same_categories():
    assert normalize_service_category(CloudProvider.AWS, "Amazon EC2") == ServiceCategory.COMPUTE
    assert normalize_service_category(CloudProvider.AZURE, "Virtual Machines") == ServiceCategory.COMPUTE
    assert normalize_service_category(CloudProvider.AWS, "Amazon S3") == ServiceCategory.STORAGE
    assert normalize_service_category(CloudProvider.AZURE, "Blob Storage") == ServiceCategory.STORAGE
    assert normalize_service_category(CloudProvider.AWS, "Amazon RDS") == ServiceCategory.DATABASE
    assert normalize_service_category(CloudProvider.AZURE, "Azure SQL") == ServiceCategory.DATABASE
    assert normalize_service_category(CloudProvider.AWS, "Quantum Mystery Service") == ServiceCategory.OTHER


def test_idle_detector_flags_compute_storage_and_object_waste():
    ec2_rec = evaluate_resource_for_waste(
        resource_type=ResourceType.EC2,
        resource_name="idle-worker-01",
        avg_cpu_pct=1.2,
        is_attached=True,
        days_idle=20,
        monthly_cost_usd=Decimal("300.00"),
    )
    assert ec2_rec is not None
    assert ec2_rec.action_type == ActionType.STOP_INSTANCE
    assert ec2_rec.estimated_monthly_savings == Decimal("300.00")

    vm_rec = evaluate_resource_for_waste(
        resource_type=ResourceType.AZURE_VM,
        resource_name="overprovisioned-vm",
        avg_cpu_pct=3.8,
        is_attached=True,
        days_idle=16,
        monthly_cost_usd=Decimal("400.00"),
    )
    assert vm_rec is not None
    assert vm_rec.action_type == ActionType.RIGHT_SIZE
    assert vm_rec.estimated_monthly_savings == Decimal("200.00")

    ebs_rec = evaluate_resource_for_waste(
        resource_type=ResourceType.EBS_VOLUME,
        resource_name="orphaned-vol",
        avg_cpu_pct=0.0,
        is_attached=False,
        days_idle=15,
        monthly_cost_usd=Decimal("80.00"),
    )
    assert ebs_rec is not None
    assert ebs_rec.action_type == ActionType.DELETE_VOLUME

    blob_rec = evaluate_resource_for_waste(
        resource_type=ResourceType.BLOB_STORAGE,
        resource_name="cold-bucket",
        avg_cpu_pct=0.0,
        is_attached=True,
        days_idle=45,
        monthly_cost_usd=Decimal("100.00"),
    )
    assert blob_rec is not None
    assert blob_rec.action_type == ActionType.ARCHIVE_STORAGE
    assert blob_rec.estimated_monthly_savings == Decimal("70.00")

    healthy = evaluate_resource_for_waste(
        resource_type=ResourceType.EC2,
        resource_name="busy-api-node",
        avg_cpu_pct=45.0,
        is_attached=True,
        days_idle=0,
        monthly_cost_usd=Decimal("500.00"),
    )
    assert healthy is None


def test_efficiency_score_and_forecasting():
    assert calculate_efficiency_score(50000.0, 5000.0) == 90.0
    projected, target = forecast_end_of_month_spend(
        mtd_spend=15000.0,
        potential_idle_savings=3000.0,
        reference_date=date(2026, 6, 15),
    )
    assert projected == 30000.0
    assert target == 27000.0


def test_fernet_encrypt_and_decrypt_roundtrip():
    secret_payload = '{"aws_access_key_id": "AKIA_TEST", "aws_secret_access_key": "SUPER_SECRET"}'
    encrypted = encrypt_credentials(secret_payload)
    assert encrypted != secret_payload
    assert "SUPER_SECRET" not in encrypted
    assert decrypt_credentials(encrypted) == secret_payload


def test_csv_exporter_neutralizes_formula_injection():
    csv_out = generate_finops_csv(
        [
            {
                "date": "2026-12-19",
                "provider": "AWS",
                "account_name": "=CMD|' /C calc'!A0",
                "service_category": "COMPUTE",
                "region": "us-east-1",
                "cost_usd": "100.00",
            }
        ]
    )
    assert "'=CMD|" in csv_out


async def _login(client: AsyncClient, email: str, password: str = "Password123!") -> str:
    res = await client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


@pytest.mark.asyncio
async def test_owasp_security_headers_present():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/health")
        assert res.status_code == 200
        assert res.headers.get("x-content-type-options") == "nosniff"
        assert res.headers.get("x-frame-options") == "DENY"


@pytest.mark.asyncio
async def test_viewer_cannot_apply_recommendation_rbac_enforced():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        viewer_token = await _login(client, "viewer@finops.dev")
        headers = {"Authorization": f"Bearer {viewer_token}"}

        recs_res = await client.get("/api/recommendations?status=OPEN", headers=headers)
        assert recs_res.status_code == 200
        open_recs = recs_res.json()
        assert len(open_recs) > 0

        apply_res = await client.post(
            f"/api/recommendations/{open_recs[0]['id']}/apply",
            headers=headers,
        )
        assert apply_res.status_code == 403


@pytest.mark.asyncio
async def test_admin_apply_recommendation_writes_audit_log():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        admin_token = await _login(client, "admin@finops.dev")
        headers = {"Authorization": f"Bearer {admin_token}"}

        recs_res = await client.get("/api/recommendations?status=OPEN", headers=headers)
        assert recs_res.status_code == 200
        open_recs = recs_res.json()
        assert len(open_recs) > 0
        target_rec = open_recs[0]

        apply_res = await client.post(
            f"/api/recommendations/{target_rec['id']}/apply",
            headers=headers,
        )
        assert apply_res.status_code == 200
        assert apply_res.json()["status"] == RecommendationStatus.APPLIED.value

    async with AsyncSessionLocal() as db:
        audit_entry = await db.scalar(
            select(AuditLog)
            .where(AuditLog.target_resource == target_rec["resource_name"])
            .order_by(AuditLog.created_at.desc())
        )
        assert audit_entry is not None
        assert audit_entry.action.startswith("APPLY_")

        rec_obj = await db.get(SavingsRecommendation, uuid.UUID(target_rec["id"]))
        if rec_obj:
            rec_obj.status = RecommendationStatus.OPEN
            res_obj = await db.get(CloudResource, rec_obj.resource_id)
            if res_obj:
                res_obj.status = ResourceStatus.ACTIVE
            await db.commit()


@pytest.mark.asyncio
async def test_audit_logs_endpoint_returns_actor_and_filters():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        admin_token = await _login(client, "admin@finops.dev")
        headers = {"Authorization": f"Bearer {admin_token}"}

        res = await client.get("/api/audit-logs?action=APPLY", headers=headers)
        assert res.status_code == 200
        logs = res.json()
        assert len(logs) > 0
        assert "actor_name" in logs[0]
        assert "APPLY" in logs[0]["action"]
