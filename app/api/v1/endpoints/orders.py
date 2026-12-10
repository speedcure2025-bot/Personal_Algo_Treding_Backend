"""Orders endpoints (alias for trading order endpoints)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.services.trading_service import TradingService

router = APIRouter()


def get_trading_service(db: Session = Depends(get_db)) -> TradingService:
    return TradingService(db)


@router.get("", response_model=dict, tags=["orders"])
def list_orders(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """List orders."""
    snapshot = trading_service.get_initial_snapshot()
    return {"orders": snapshot.get("orders", [])}
