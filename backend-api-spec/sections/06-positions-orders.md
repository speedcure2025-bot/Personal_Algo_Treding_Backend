# Section 6 — Positions & Orders

**Domain:** Order management & position lifecycle  
**Contract source:** `src/store/useTradingStore.js`, `src/services/riskValidationService.js`  
**Frontend state:** `useTradingStore.positions`, `useTradingStore.orders`, `useTradingStore.trades`  
**Auth required:** Yes (owner session)  
**Base URLs:** `/api/v1/positions` and `/api/v1/orders`

> **FIX:** Previous spec placed all endpoints under `/api/v1/trading/positions/...` and `/api/v1/trading/orders/...`. The backend `api.py` registers separate routers at `/positions` and `/orders`. All endpoint paths in this section now use those correct prefixes.

---

## 6.1 GET /positions — List all open positions

> **NEW ENDPOINT** — Added because `PositionsOrdersPage.jsx` and `PositionsTable.jsx` need to independently fetch and refresh the open positions list in Phase 2 (without reloading the full trading snapshot).

**Frontend consumer:** `PositionsOrdersPage.jsx`, `PositionsTable.jsx`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "ok": true,
  "positions": [
    {
      "id": "POS-101",
      "symbol": "NIFTY 31DEC FUT",
      "strategyId": "STRAT-01",
      "side": "BUY",
      "qty": 150,
      "avgPrice": 24385.50,
      "ltp": 24442.25,
      "entryTime": "2026-12-04T10:32:48",
      "tickSize": 0.05,
      "volatility": 6.5,
      "marginRate": 0.14
    }
  ],
  "count": 4
}
```

**Note:** `unrealizedPnl` is NOT included in the position response — it is computed client-side using `calculatePositionPnL(position)`: `BUY → (ltp − avgPrice) × qty`; `SELL → (avgPrice − ltp) × qty`. The client always has `avgPrice`, `ltp`, `qty`, and `side` to compute it. Do not add `unrealizedPnl` to the backend model or response as it creates inconsistency across endpoints.

---

## 6.2 POST /positions/:positionId/square-off — Square off a position

**Frontend caller:** `PositionsTable.jsx` → `useTradingStore.squareOffPosition(positionId)` (confirmation-gated)

**Request payload:** `none` (positionId in URL path)

**Behavior (must execute atomically):**
1. Find position by id; compute `realizedPnl`: `BUY → (ltp − avgPrice) × qty`; `SELL → (avgPrice − ltp) × qty`
2. Create closing order: side = opposite, type = `MARKET`, qty = position qty, price = current ltp, status = `executed`
3. Create completed trade: entry/exit times, prices, realized pnl
4. Remove the position record
5. Recompute `account.usedMargin`, `account.availableMargin`, `account.todayPnl`, strategy `todayPnl`
6. Append INFO log entry

**Response success (200 OK):**
```json
{
  "ok": true,
  "positionId": "POS-101",
  "symbol": "NIFTY 31DEC FUT",
  "side": "BUY",
  "qty": 150,
  "exitPrice": 24442.25,
  "realizedPnl": 8511.25,
  "closingOrderId": "ORD-9051",
  "tradeId": "TRD-2411",
  "message": "Squared off NIFTY 31DEC FUT (BUY 150 qty @ ₹24,442.25). Realized P&L: +₹8,511.25."
}
```

**Response failure (404 Not Found):**
```json
{ "ok": false, "code": "NOT_FOUND", "message": "Position not found." }
```

---

## 6.3 GET /orders — List all orders with optional status filter

> **NEW ENDPOINT** — Added because `OrdersPanel.jsx` has four tabs (Open / Executed / Rejected / Cancelled) with live counts and needs to independently fetch orders by status in Phase 2.

**Frontend consumer:** `OrdersPanel.jsx`

**Request payload:** `none`

**Query params (optional):**
| Param | Type | Description |
|-------|------|-------------|
| `status` | string | Filter by order status: `open \| executed \| rejected \| cancelled` |
| `strategyId` | string | Filter by strategy |
| `symbol` | string | Filter by symbol |
| `limit` | integer | Max results to return (default: 200) |
| `offset` | integer | Pagination offset (default: 0) |

**Response success (200 OK):**
```json
{
  "ok": true,
  "orders": [
    {
      "id": "ORD-9048",
      "time": "2026-12-04T14:12:08",
      "strategyId": "STRAT-01",
      "symbol": "NIFTY 31DEC FUT",
      "side": "SELL",
      "type": "SL",
      "qty": 150,
      "price": 24340.00,
      "status": "open",
      "reason": null
    }
  ],
  "count": 1,
  "total": 48
}
```

---

## 6.4 POST /orders/:orderId/cancel — Cancel an open order

> **FIX:** Endpoint path corrected from `POST /trading/orders/:orderId/cancel` to `POST /orders/:orderId/cancel`.

**Frontend caller:** `OrdersPanel.jsx` → `useTradingStore.cancelOpenOrder(orderId)`

**Request payload:** `none` (orderId in URL path)

**No-op condition:** order not found or order status is not `"open"`.

**Response success (200 OK):**
```json
{
  "ok": true,
  "orderId": "ORD-9048",
  "status": "cancelled",
  "symbol": "NIFTY 31DEC FUT",
  "message": "Order ORD-9048 for NIFTY 31DEC FUT cancelled."
}
```

**Response failure (404 Not Found):**
```json
{ "ok": false, "code": "NOT_FOUND", "message": "Order not found." }
```

**Response failure (409 Conflict):**
```json
{ "ok": false, "code": "NOT_CANCELLABLE", "message": "Only open orders can be cancelled." }
```

---

## 6.5 POST /orders — Place / submit a new order

> **FIX:** Endpoint path corrected from `POST /trading/orders` to `POST /orders`.

**Frontend caller:** Order placement flow → `useTradingStore.submitSimulatedOrder({ strategyId, symbol, side, type, qty, price })`

**Request payload:**
```json
{
  "strategyId": "STRAT-01",
  "symbol": "NIFTY 31DEC FUT",
  "side": "BUY",
  "type": "LIMIT",
  "qty": 150,
  "price": 24300.00
}
```
*`side` ∈ `BUY | SELL`; `type` ∈ `MARKET | LIMIT` (default `LIMIT`)*

**Validation rules (applied in order):**
1. `qty` must be > 0 — else reject with reason `"Invalid order quantity"`
2. `qty` must not exceed `riskSettings.maxOrderQty` — else reject with reason `"Qty limit"`
3. If `type === MARKET` and current open positions count >= `riskSettings.maxOpenPositions` — else reject with reason `"Max open positions limit reached"`

**Response success — MARKET executed (200 OK):**
```json
{
  "ok": true,
  "orderId": "ORD-9052",
  "status": "executed",
  "positionId": "POS-111",
  "message": "NIFTY 31DEC FUT BUY 150 qty executed at ₹24,300.00."
}
```

**Response success — LIMIT placed as open (200 OK):**
```json
{
  "ok": true,
  "orderId": "ORD-9053",
  "status": "open",
  "message": "ORD-9053: NIFTY 31DEC FUT BUY 150 qty added to Open Orders."
}
```

**Response failure — rejected (200 OK with rejected status):**
```json
{
  "ok": false,
  "orderId": "ORD-9054",
  "status": "rejected",
  "reason": "Qty limit",
  "message": "NIFTY 31DEC FUT (650 qty) exceeded max order quantity (max 500)."
}
```
```json
{
  "ok": false,
  "orderId": "ORD-9055",
  "status": "rejected",
  "reason": "Max open positions limit reached",
  "message": "Cannot open new position: 6/6 positions open."
}
```

**Note:** Rejected orders are still persisted to the order book with status `"rejected"` and the rejection reason. This matches the frontend behaviour which shows rejected orders in the Rejected tab.

---

## Order & Position Statuses

**Order statuses:** `open | executed | rejected | cancelled`

**Rejection reasons:** `Qty limit`, `Invalid order quantity`, `Max open positions limit reached`, `RMS trigger sync timeout (ERR_RMS_408)`

---

## Implementation Notes

- Square-off (6.2) must execute atomically: position deletion, order creation, trade creation, and account recalculation must all succeed or all roll back.
- All order and position mutations must append a log entry to the audit log (Section 10).
- The `unrealizedPnl` field must NOT be persisted on the `Position` model and must NOT appear in any position API response — compute it client-side only.
