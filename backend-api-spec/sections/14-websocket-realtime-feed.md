# Section 14 — WebSocket Real-Time Feed (Phase 2)

**Domain:** Live broker price feed — replaces Phase 1 simulation tick loop  
**Phase:** Phase 2 only. This section has no Phase 1 equivalent.  
**Contract rationale:** The entire Phase 1 simulation runs on a client-side `setInterval` calling `tickSimulation()`. In Phase 2, prices arrive from the broker OMS (Kite Connect) via WebSocket push. This section defines the connection contract, message schema, and fallback behaviour so the Phase 2 integration can be built without touching any UI components.  
**Auth required:** Yes — session token passed in the WebSocket handshake

---

## 14.1 WebSocket Connection

**Endpoint:** `wss://<host>/api/v1/ws/feed`

**Authentication:** Pass the session token as a query parameter during the handshake (since WebSocket upgrade requests cannot carry custom headers in browsers):

```
wss://<host>/api/v1/ws/feed?token=<session_token>
```

The server must validate the token before completing the upgrade. If the token is invalid or expired, return HTTP 401 and refuse the upgrade.

**Connection lifecycle:**
1. Client opens WebSocket connection with session token
2. Server validates token; on success, begins streaming tick messages
3. Client sends `ping` frames every 10 seconds; server responds with `pong`
4. If the server receives no `ping` within 15 seconds, it closes the connection with code `4000` (stale client)
5. Client must reconnect with exponential back-off on close: 1s → 2s → 4s → 8s → 16s (max), reset on successful reconnect

---

## 14.2 Server → Client Message Types

All messages are JSON objects with a `type` field.

---

### 14.2.1 `tick` — Market price update (1 per second when market is open)

Equivalent to the response from `POST /simulation/tick` (Section 12.1).

```json
{
  "type": "tick",
  "tickCounter": 1001,
  "simulatedClockIso": "2026-12-04T14:19:25",
  "positions": [
    { "id": "POS-101", "ltp": 24442.30, "strategyActive": true }
  ],
  "strategies": [
    { "id": "STRAT-01", "status": "running", "todayPnl": 4200.00 }
  ],
  "account": {
    "todayPnl": 13200.75,
    "usedMargin": 450000,
    "availableMargin": 2049999.25,
    "mode": "live"
  },
  "intradaySeries": [
    { "time": "14:19", "pnl": 13200.75 }
  ],
  "dailyLossLimitBreached": false,
  "isStaleData": false,
  "staleSeconds": 0
}
```

---

### 14.2.2 `broker_status` — Broker connection state change

Sent when the broker connection is established, lost, or restored.

```json
{
  "type": "broker_status",
  "brokerConnected": false,
  "message": "Broker connection lost! Strategy Start controls locked until connection recovers.",
  "at": "2026-12-04T14:19:30.000Z"
}
```

---

### 14.2.3 `stale_warning` — Feed stale (no tick for ≥5 seconds)

Sent when the backend has not received a price update from the broker for 5 or more seconds.

```json
{
  "type": "stale_warning",
  "isStaleData": true,
  "staleSeconds": 7,
  "lastTickAt": "2026-12-04T14:19:23.000Z"
}
```

---

### 14.2.4 `daily_loss_breach` — Daily loss limit breached

Sent once when `account.todayPnl` crosses below `−riskSettings.dailyLossLimit`.

```json
{
  "type": "daily_loss_breach",
  "todayPnl": -36500.00,
  "dailyLossLimit": 35000,
  "stoppedStrategies": ["STRAT-01", "STRAT-02", "STRAT-03"],
  "at": "2026-12-04T14:22:11.000Z"
}
```

---

### 14.2.5 `strategy_update` — Strategy state changed server-side

Sent when the backend changes a strategy's status (e.g., auto-stop on daily loss breach or error injection).

```json
{
  "type": "strategy_update",
  "strategyId": "STRAT-01",
  "status": "stopped",
  "lossLimitStopped": true,
  "errorMessage": null
}
```

---

### 14.2.6 `error` — Server-side error

Sent when the backend encounters a non-fatal error it wants the client to surface.

```json
{
  "type": "error",
  "code": "FEED_INTERRUPTED",
  "message": "Broker OMS tick feed interrupted. Attempting reconnect.",
  "at": "2026-12-04T14:19:30.000Z"
}
```

---

### 14.2.7 `connected` — Connection confirmed

Sent immediately after a successful WebSocket upgrade to confirm the connection is live.

```json
{
  "type": "connected",
  "sessionId": "SES-9004",
  "serverTime": "2026-12-04T14:18:24.000Z",
  "simulatedClockIso": "2026-12-04T14:18:24"
}
```

---

## 14.3 Client → Server Message Types

---

### 14.3.1 `ping` — Heartbeat

```json
{ "type": "ping", "sentAt": 1733307565000 }
```

Server responds with:
```json
{ "type": "pong", "sentAt": 1733307565000, "serverMs": 1733307565003 }
```

---

### 14.3.2 `subscribe` — Subscribe to specific position or strategy updates

Optional. If not sent, the server streams all positions and strategies.

```json
{ "type": "subscribe", "positionIds": ["POS-101", "POS-102"], "strategyIds": ["STRAT-01"] }
```

---

## 14.4 Close Codes

| Code | Meaning |
|------|---------|
| `4000` | Stale client — no ping received within 15 seconds |
| `4001` | Session expired — token is no longer valid |
| `4002` | Server restart — client should reconnect immediately |
| `4003` | Unauthorized — token was invalid at connection time |

---

## 14.5 Fallback to Polling

If the client cannot establish a WebSocket connection (e.g., proxy stripping upgrade headers), it should fall back to polling `POST /simulation/tick` (Section 12.1) at 1-second intervals. The polling endpoint returns the same data shape as the `tick` WebSocket message.

Fallback detection: if the WebSocket connection fails to open within 3 seconds, switch to polling mode and log a WARNING entry.

---

## Frontend Integration Notes

The frontend currently calls `useTradingStore.tickSimulation()` via `setInterval`. In Phase 2:

1. Replace `useMarketSimulation` hook with a `useWebSocketFeed` hook that opens the WebSocket connection
2. On receiving a `tick` message, call `useTradingStore.applyTickUpdate(tickData)` (new action to add)
3. On receiving `broker_status`, `stale_warning`, `daily_loss_breach`, `strategy_update` — call corresponding store actions
4. On connection close: set `isStaleData = true`, start reconnection back-off, surface a stale-data banner
5. The existing `OperationalBanners.jsx` and `StaleDataWarning` components require no changes — they read the same store fields

---

## Implementation Notes

- Use `FastAPI WebSocket` (`from fastapi import WebSocket`) for the server implementation.
- Authenticate by decoding the `token` query parameter using the same `decode_token()` function used by REST endpoints.
- Run the tick broadcast in a background task; do not block the WebSocket handler.
- Use `asyncio.Lock` or a `ConnectionManager` class to manage multiple concurrent connections (though this app is single-owner, the structure should support reconnects gracefully).
- The WebSocket feed is the **sole source of truth** for live price data in Phase 2. The REST tick endpoint (12.1) exists only as a fallback.
