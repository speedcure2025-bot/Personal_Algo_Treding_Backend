"""Orders endpoints — Section 6 of backend-api-spec."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.order import Order
from app.services.trading_service import TradingService
from app.api.v1.schemas.trading import SubmitOrderRequest

router = APIRouter()


def get_trading_service(db: Session = Depends(get_db)) -> TradingService:
    return TradingService(db)


# ---------------------------------------------------------------------------
# 6.3  GET /orders
# ---------------------------------------------------------------------------

@router.get("", response_model=dict, tags=["orders"])
def list_orders(
    status: Optional[str] = Query(None, description="Filter: open | executed | rejected | cancelled"),
    strategy_id: Optional[str] = Query(None, alias="strategyId"),
    symbol: Optional[str] = Query(None),
    limit: int = Query(200, ge=1),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """List orders with optional filtering (spec 6.3)."""
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)
    if strategy_id:
        query = query.filter(Order.strategy_id == strategy_id)
    if symbol:
        query = query.filter(Order.symbol == symbol)

    total = query.count()
    orders = query.order_by(Order.time.desc()).offset(offset).limit(limit).all()

    return {
        "ok": True,
        "orders": [
            {
                "id": o.id,
                "time": o.time,
                "strategyId": o.strategy_id,
                "symbol": o.symbol,
                "side": o.side,
                "type": o.type,
                "qty": o.qty,
                "price": o.price,
                "status": o.status,
                "reason": o.reason,
            }
            for o in orders
        ],
        "count": len(orders),
        "total": total,
    }


# ---------------------------------------------------------------------------
# 6.4  POST /orders/{orderId}/cancel
# ---------------------------------------------------------------------------

@router.post("/{order_id}/cancel", response_model=dict, tags=["orders"])
def cancel_order(
    order_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Cancel an open order (spec 6.4)."""
    result = trading_service.cancel_open_order(order_id)
    if not result["ok"]:
        code = result.get("code")
        status_code = 404 if code == "NOT_FOUND" else 409
        raise HTTPException(status_code=status_code, detail=result)
    return result


# ---------------------------------------------------------------------------
# 6.5  POST /orders
# ---------------------------------------------------------------------------

@router.post("", response_model=dict, tags=["orders"])
def place_order(
    body: SubmitOrderRequest,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Place / submit a new simulated order (spec 6.5)."""
    result = trading_service.submit_simulated_order(body.model_dump())
    return result
