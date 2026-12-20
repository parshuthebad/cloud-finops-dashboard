from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.middleware import SecurityAndLoggingMiddleware
from app.routers import accounts, analytics, audit_logs, auth, budgets, exports, health, recommendations

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Multi-Cloud FinOps Cost Optimization, Forecasting & Governance API",
    docs_url="/docs",
)

app.add_middleware(SecurityAndLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(analytics.router)
app.include_router(recommendations.router)
app.include_router(budgets.router)
app.include_router(exports.router)
app.include_router(audit_logs.router)
