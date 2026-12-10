# Section 6 — Positions & Orders

**Domain:** Order management & position lifecycle  
**Contract source:** `src/store/useTradingStore.js` (actions), `src/services/riskValidationService.js` (order validation), `src/data/initialMockData.js` (seed data)  
**Frontend state:** `useTradingStore.positions`, `useTradingStore.orders`, `useTradingStore.trades`, `useTradingStore.account`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/trading`

---

## 6.1 POST /trading/positions/:positionId/square-off — Square off position
**Frontend caller:** `PositionsTable.jsx` → `useTradingStore.squareOffPosition(positionId)` (confirmation-gated)

**Request payload:** `none` (positionId in URL)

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

**Behavior:**
1. Find position by id; compute `realizedPnl = calculatePositionPnL(pos)`
2. Create closing order (`ORD-<seq>`): side = opposite of position, type `MARKET`, qty = position qty, price = position ltp, status `EXECUTED`
3. Create completed trade (`TRD-<seq>`): entry/exit times/prices, pnl = realized
4. Remove position; prepend closing order + trade to arrays
5. Recompute derived state (account, strategies, intraday series)
6. Log INFO event; push success toast

**No-op:** if position not found.

---

## 6.2 POST /trading/orders/:orderId/cancel — Cancel open order
**Frontend caller:** `OrdersPanel.jsx` → `useTradingStore.cancelOpenOrder(orderId)`

**Request payload:** `none` (orderId in URL)

**Response success (200 OK):**
```json
{ "ok": true, "orderId": "ORD-9048", "status": "cancelled", "symbol": "NIFTY 31DEC FUT", "message": "Order ORD-9048 for NIFTY 31DEC FUT cancelled." }
```

**No-op:** if order not found or status !== `open`.

---

## 6.3 POST /trading/orders — Place / submit simulated order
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

**Response success — MARKET executed (200 OK):**
```json
{ "ok": true, "orderId": "ORD-9052", "status": "executed", "positionId": "POS-111", "message": "NIFTY 31DEC FUT BUY 150 qty executed at ₹24,300.00." }
```

**Response success — LIMIT placed as open (200 OK):**
```json
{ "ok": true, "orderId": "ORD-9053", "status": "open", "message": "ORD-9053: NIFTY 31DEC FUT BUY 150 qty added to Open Orders." }
```

**Response failure — rejected (400 Bad Request):**
```json
{ "ok": false, "reason": "Qty limit", "orderId": "ORD-9054", "status": "rejected", "message": "NIFTY 31DEC FUT (650 qty) exceeded max order quantity (max 500)." }
```
```json
{ "ok": false, "reason": "Max open positions limit reached", "orderId": "ORD-9055", "status": "rejected", "message": "Cannot open new position: 6/6 positions open." }
```

**Validation (`riskValidationService.validateOrder`):**
1. Qty must be > 0; else `Invalid order quantity`
2. Qty must not exceed `riskSettings.maxOrderQty`; else `Qty limit`
3. If `type === MARKET` and positions count >= `maxOpenPositions`; else `Max open positions limit reached`

**Sequence counters:** `orderSeq` starts 9050; `tradeSeq` 2410; `posSeq` 110

---

## Positions & Orders page (tabs)
**Frontend caller:** `PositionsOrdersPage.jsx` (route `/positions-orders`)

**Tabs:** `Open` / `Executed` / `Rejected` with live counts

**Consumes:** `positions`, `account`, `simulatedClockIso`

**Capabilities:** live mark-to-market positions with confirmation-gated Square Off; order tabs filtered by status; open-order cancellation; rejection reasons displayed (`Qty limit`, RMS fault codes)

---

## Positions table
**Frontend caller:** `PositionsTable.jsx`

**Consumes:** `positions`, `strategies`, `squareOffPosition`

**Displays:** symbol, side, qty, avg price, LTP, unrealized P&L, margin, strategy, entry time, square-off action

---

## Orders panel
**Frontend caller:** `OrdersPanel.jsx`

**Consumes:** `orders`, `strategies`, `cancelOpenOrder`

**Displays:** order id, time, strategy, symbol, side, type, qty, price, status, reason; cancel button for `OPEN` orders

---

## Order statuses: `open | executed | rejected | cancelled`  
**Rejection reasons observed:** `Qty limit`, `RMS trigger sync timeout (ERR_RMS_408)`, `Max open positions limit reached`
