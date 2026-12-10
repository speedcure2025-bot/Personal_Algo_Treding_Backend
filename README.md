# Algo Control Backend (FastAPI)

Backend API for the **Algo Control** Personal Algorithmic Trading Control Panel.
This is a separate project from the frontend, which lives at the repo root.

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── api/
│   │   ├── deps.py          # Dependencies (db, auth)
│   │   └── v1/
│   │       ├── api.py       # Router aggregation
│   │       ├── endpoints/   # Route handlers (one per domain)
│   │       └── schemas/     # Pydantic request/response models
│   ├── core/
│   │   ├── config.py        # Pydantic settings
│   │   └── security.py      # Password hashing, JWT
│   ├── db/
│   │   ├── base.py          # SQLAlchemy declarative base
│   │   └── session.py       # Engine, session, init
│   ├── models/              # SQLAlchemy ORM models
│   ├── services/            # Business logic (one per domain)
│   └── utils/
├── migrations/              # Alembic migrations
├── tests/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── pyproject.toml
```

## API Sections

| Section | Prefix | Endpoints |
|---------|--------|-----------|
| Authentication & Sessions | `/api/v1/auth` | login, restore-session, verify-mfa, password-reset, session lifecycle |
| KYC Verification | `/api/v1/kyc` | profile, status, timeline, section saves, document upload, submit |
| Account Security | `/api/v1/security` | overview, change-password, MFA setup, recovery codes, session revocation |
| Trading Engine & Market Data | `/api/v1/trading` | snapshot, tick, broker toggle, feed pause, loss breach, reset |
| Strategies | `/api/v1/trading/strategies` | start, pause, stop, acknowledge-error, mode, capital |
| Positions & Orders | `/api/v1/positions`, `/api/v1/orders` | list positions, list orders, square-off, cancel, submit |
| Risk Management | `/api/v1/risk` | settings, validation (daily-loss, positions, order, capital), metrics |
| Performance & Trade Log | `/api/v1/performance` | trades, filters, analytics (pnl, margin, chart, stats) |
| Dashboard & Market Overview | `/api/v1/dashboard` | summary, intraday-pnl, strategies, risk-summary, positions, alerts, mode |
| Audit & Operational Logs | `/api/v1/logs` | get logs, create log event |
| Kill Switch | `/api/v1/kill-switch` | execute, banner, dialog open/close/dismiss |
| Simulation & Tick Engine | `/api/v1/simulation` | tick, mark-to-market, clock advance, broker/feed toggle, reset |
| Utility / Shared Services | `/api/v1/utils` | log-event, format-currency/pnl/time, export-csv, pnl/margin, toast |

## Getting Started

### Local Development

```bash
cd backend

# Copy environment variables
cp .env.example .env

# Install dependencies
pip install -r requirements.txt

# Initialize database
alembic upgrade head

# Run server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker

```bash
cd backend
docker-compose up --build
```

## API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI spec: `http://localhost:8000/api/v1/openapi.json`

## Design Notes

- Each backend domain mirrors a frontend-integrated API contract from `../backend-api-spec/sections/`.
- Business logic lives in `app/services/` (one service per domain).
- Route handlers live in `app/api/v1/endpoints/` (one router per domain).
- Pydantic schemas live in `app/api/v1/schemas/` (one module per domain).
- SQLAlchemy ORM models live in `app/models/`.
- `MOCK_MODE=true` in `.env` enables demo-mode behavior for development.
