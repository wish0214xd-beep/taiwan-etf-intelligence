# Backend

FastAPI service for Taiwan ETF Intelligence.

## Local run

From this directory:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health: http://127.0.0.1:8000/api/v1/health
- OpenAPI docs: http://127.0.0.1:8000/docs

The health endpoint checks only that the API process responds. It does not imply that PostgreSQL or a market-data source is connected.
