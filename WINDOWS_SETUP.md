# Windows Setup
1. Install Python 3.12 and Git.
2. Create and activate `.venv`.
3. Install `requirements.txt`.
4. Copy `.env.example` to `.env`.
5. For local use keep `DATABASE_URL=sqlite:///./inventory_management.db`.
6. Run `alembic upgrade head`.
7. Run `python -m scripts.seed`.
8. Start with `uvicorn app.main:app --reload`.
