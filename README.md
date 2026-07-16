# Enterprise Inventory Management API

A production-oriented FastAPI backend for warehouses, catalog, suppliers, procurement, stock ledger, inter-warehouse transfers, reservations, cycle counts, alerts, auditing, and analytics.

![image](image.png)
## Major modules
- Enterprise authentication with rotating refresh tokens and reuse detection
- Eight-role RBAC
- Warehouses, suppliers, categories and products
- Per-warehouse balances and immutable stock movement ledger
- Purchase orders, approval and partial/full goods receipt
- Inter-warehouse transfer dispatch and receipt
- Stock reservations, releases and fulfillment
- Cycle counts with approved variance posting
- Low-stock alerts, valuation, dashboard and audit logs

## Local setup
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## Demo password
All seeded users use `Password@123`.

## Important production notes
Replace secrets, use PostgreSQL, enable TLS, configure a real mail provider, externalize logs, use managed Redis, add backup/restore automation, and enforce organization-specific audit-retention policies before production use.
