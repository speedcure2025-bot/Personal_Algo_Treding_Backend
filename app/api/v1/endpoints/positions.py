"""Positions endpoints — Section 6 of backend-api-spec."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.position import Position
from app.services.trading_service import TradingService

router = APIRouter()


def get_trading_service(db: Session = Depends(get_db)) -> TradingService:
    return TradingService(db)


# ---------------------------------------------------------------------------
# 6.1  GET /positions
# ---------------------------------------------------------------------------

@router.get("", response_model=dict, tags=["positions"])
def list_positions(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """List all open positions (spec 6.1)."""
    positions = db.query(Position).all()
    return {
        "ok": True,
        "positions": [
            {
                "id": p.id,
                "symbol": p.symbol,
                "strategyId": p.strategy_id,
                "side": p.side,
                "qty": p.qty,
                "avgPrice": p.avg_price,
                "ltp": p.ltp,
                "entryTime": p.entry_time,
                "tickSize": p.tick_size,
                "volatility": p.volatility,
                "marginRate": p.margin_rate,
            }
            for p in positions
        ],
        "count": len(positions),
    }


# ---------------------------------------------------------------------------
# 6.2  POST /positions/{positionId}/square-off
# ---------------------------------------------------------------------------

@router.post("/{position_id}/square-off", response_model=dict, tags=["positions"])
def square_off_position(
    position_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Square off an open position atomically (spec 6.2)."""
    result = trading_service.square_off_position(position_id)
    if not result["ok"]:
        raise HTTPException(status_code=404, detail=result)
    return result
