"""API router aggregation - mounts all domain routers."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    kyc,
    security,
    trading,
    strategies,
    positions,
    orders,
    risk,
    performance,
    dashboard,
    logs,
    kill_switch,
    simulation,
)

api_router = APIRouter()

# Authentication & Sessions
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])

# KYC Verification
api_router.include_router(kyc.router, prefix="/kyc", tags=["kyc"])

# Account Security
api_router.include_router(security.router, prefix="/security", tags=["security"])

# Trading Engine & Market Data (includes strategy lifecycle routes)
api_router.include_router(trading.router, prefix="/trading", tags=["trading"])

# Strategies
api_router.include_router(strategies.router, prefix="/strategies", tags=["strategies"])

# Positions & Orders
api_router.include_router(positions.router, prefix="/positions", tags=["positions"])
api_router.include_router(orders.router, prefix="/orders", tags=["orders"])

# Risk Management
api_router.include_router(risk.router, prefix="/risk", tags=["risk"])

# Performance & Trade Log
api_router.include_router(
    performance.router, prefix="/performance", tags=["performance"]
)

# Dashboard & Market Overview
api_router.include_router(
    dashboard.router, prefix="/dashboard", tags=["dashboard"]
)

# Audit & Operational Logs
api_router.include_router(logs.router, prefix="/logs", tags=["logs"])

# Kill Switch
api_router.include_router(
    kill_switch.router, prefix="/kill-switch", tags=["kill-switch"]
)

# Simulation & Tick Engine
api_router.include_router(
    simulation.router, prefix="/simulation", tags=["simulation"]
)
# NOTE: Section 13 (Utility / Shared Services) items are all client-side only
# per spec — none of them are exposed as backend endpoints.
