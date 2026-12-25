# OpsFlo AI Developer Intern Assignment

- **Task 1:** Intelligent Maintenance Agent (LLM classification + SQLite)
- **Task 5:** Structured Tool Calling (native Groq function calling)

Stack: Python 3.11, FastAPI, Groq SDK (only LLM provider), SQLite, SQLAlchemy 2, Pydantic 2, Pytest.

## Setup (Windows PowerShell)

```powershell
Set-Location .\opsflo-ai-assignment
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env    # then set GROQ_API_KEY in .env
python -m uvicorn app.main:app --reload
```

Swagger UI: http://127.0.0.1:8000/docs

The SQLite table is created automatically at startup. There are no migrations.

## Configuration

| Variable | Default |
|---|---|
| GROQ_API_KEY | none (LLM endpoints return 503 without it) |
| GROQ_MODEL | openai/gpt-oss-120b (open-weight model hosted by Groq) |
| DATABASE_URL | sqlite:///./opsflo.db |
| LOG_LEVEL | INFO |
| AUDIT_LOG_PATH | logs/audit.jsonl |
| GROQ_TIMEOUT_SECONDS / GROQ_MAX_RETRIES | 20 / 2 |

## Endpoints

| Method | Path | Notes |
|---|---|---|
| POST | /api/v1/complaints | `{"complaint": "..."}`, returns 201 |
| GET | /api/v1/complaints | `page`, `page_size`, `category`, `priority` |
| GET | /api/v1/complaints/{id} | 404 if absent |
| POST | /api/v1/tools/execute | `{"query": "..."}` |
| GET | /health | app and database status |

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/tools/execute -Method Post -ContentType "application/json" -Body '{"query":"Calculate downtime cost for 5 hours at 2000 per hour"}'
```

Tool status is `success`, `clarification_needed` or `no_tool`. Failures return
`{"status": "error", "error": {"code", "message"}}` with 422, 429, 502, 503 or 504.

Samples are in `samples/` (produced with a mocked model).

## Tests

```powershell
python -m pytest -m "not live" -v                                # offline, mocked
$env:RUN_LIVE_TESTS="1"; python -m pytest -m live -v   # real Groq calls
```

See `documentation/` for architecture, assumptions, trade-offs, testing, production
improvements and interview notes.

### Verify Task 5 edge cases on Groq

Run from the folder containing requirements.txt with your virtual environment active
and GROQ_API_KEY set in .env. These tests make real Groq calls and use temporary storage.

```powershell
$env:RUN_LIVE_TESTS = "1"
python -m pytest tests/test_live_groq.py -k edge_cases -v
Remove-Item Env:RUN_LIVE_TESTS
```

| Input | Expected outcome |
|---|---|
| Calculate downtime cost for -5 hours at 2000 per hour. | HTTP 422, invalid_tool_arguments |
| Calculate downtime cost for 5 hours. | HTTP 200, clarification_needed |
| What is the capital of France? | HTTP 200, no_tool |

If a request still fails, check the terminal for the Groq HTTP status, model and
provider code. Keep the API key, user reports and raw provider responses private.
