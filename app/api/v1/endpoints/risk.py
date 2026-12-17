"""Risk management endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.risk import (
    RiskSettingsRequest,
    RiskSettingsResponse,
    RiskSettingsGetResponse,
    DailyLossLimitCheck,
    DailyLossLimitResult,
    MaxOpenPositionsCheck,
    MaxOpenPositionsResult,
    OrderValidationRequest,
    OrderValidationResult,
    StrategyCapitalValidationRequest,
    StrategyCapitalValidationResult,
    CanStartStrategyRequest,
    CanStartStrategyResult,
    RiskUsageMetricsRequest,
    RiskUsageMetricsResponse,
    ErrorResponse,
)
from app.services.risk_service import RiskService

router = APIRouter()


def get_risk_service(db: Session = Depends(get_db)) -> RiskService:
    return RiskService(db)


@router.get("/settings", response_model=dict, tags=["risk"])
def get_risk_settings(
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Get current risk settings."""
    return risk_service.get_risk_settings()


@router.post("/settings", response_model=dict, tags=["risk"])
def save_risk_settings(
    request: RiskSettingsRequest,
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Save risk settings."""
    return risk_service.save_risk_settings(request.model_dump())


@router.post("/validate/daily-loss-limit", response_model=dict, tags=["risk"])
def check_daily_loss_limit(
    request: DailyLossLimitCheck,
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Check daily loss limit breach."""
    return risk_service.is_daily_loss_limit_breached(request.today_pnl, request.model_dump()["risk_settings"])


@router.post("/validate/max-open-positions", response_model=dict, tags=["risk"])
def check_max_open_positions(
    request: MaxOpenPositionsCheck,
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Check max open positions."""
    return risk_service.is_max_open_positions_reached(request.open_positions_count, request.model_dump()["risk_settings"])


@router.post("/validate/order", response_model=dict, tags=["risk"])
def validate_order(
    request: OrderValidationRequest,
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Validate order against risk settings."""
    return risk_service.validate_order(request.order_draft, request.model_dump()["risk_settings"])


@router.post("/validate/strategy-capital", response_model=dict, tags=["risk"])
def validate_strategy_capital(
    request: StrategyCapitalValidationRequest,
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Validate strategy capital allocation."""
    data = request.model_dump()
    return risk_service.validate_strategy_capital(
        allocated_capital=data["allocated_capital"],
        risk_settings=data["risk_settings"],
        strategies=data.get("strategies", []),
        strategy_id=data.get("strategy_id"),
        account_capital=data.get("account_capital"),
    )


@router.post("/validate/can-start-strategy", response_model=dict, tags=["risk"])
def can_start_strategy(
    request: CanStartStrategyRequest,
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Check if strategy can start."""
    return risk_service.can_start_strategy(
        request.strategy,
        request.broker_connected,
        request.daily_loss_breached,
    )


@router.post("/metrics", response_model=dict, tags=["risk"])
def compute_risk_usage_metrics(
    request: RiskUsageMetricsRequest,
    risk_service: RiskService = Depends(get_risk_service),
    current_user=Depends(get_current_user),
):
    """Compute risk usage metrics."""
    data = request.model_dump()
    return risk_service.compute_risk_usage_metrics(
        today_pnl=data["today_pnl"],
        positions=data.get("positions", []),
        strategies=data.get("strategies", []),
        account_capital=data["account_capital"],
        risk_settings=data["risk_settings"],
    )
