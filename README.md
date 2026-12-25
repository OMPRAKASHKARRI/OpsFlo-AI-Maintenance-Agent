# OpsFlo AI Maintenance Agent

A FastAPI service for triaging industrial equipment complaints, estimating maintenance costs and summarizing repair reports. Groq handles language understanding and tool selection. Python validates the inputs, performs the calculations and stores classified complaints in SQLite.

**OpsFlo AI Developer Intern assessment** · [Task 1](#task-1--intelligent-maintenance-agent) · [Task 5](#task-5--structured-tool-calling) · [Testing](#testing) · [Design notes](#design-notes)

| Assessment task | What the API returns |
| --- | --- |
| **1 · Intelligent Maintenance Agent** | A stored complaint with a category, priority, reason, ID and UTC timestamp |
| **5 · Structured Tool Calling** | A validated tool result, a clarification request or a decision that no tool applies |

## Quick start

Use Python 3.11 and Git. A Groq API key is required for live classification, tool selection and integration tests. The offline suite runs without a key.

### 1. Clone the repository

```sh
git clone https://github.com/OMPRAKASHKARRI/OpsFlo-AI-Maintenance-Agent.git
cd OpsFlo-AI-Maintenance-Agent/opsflo-ai-assignment
```

Run all remaining commands from **`opsflo-ai-assignment/`**, the directory containing `requirements.txt` and `pytest.ini`.

### 2. Install dependencies

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

**macOS or Linux**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

### 3. Configure Groq and start the API

Create a key in the [Groq Console](https://console.groq.com/keys) and set `GROQ_API_KEY` in your local `.env`. Keep the key out of version control. Groq is the only inference provider. The default model ID is `openai/gpt-oss-120b`.

```sh
python -m uvicorn app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the examples below. The service creates the SQLite tables on startup.

[GET /health](http://127.0.0.1:8000/health) checks database connectivity. The `groq_configured` flag indicates whether a key is present. Run the live tests to verify that Groq accepts it.

## API reference

Base URL · `http://127.0.0.1:8000`

| Method | Path | Purpose | Success |
| --- | --- | --- | --- |
| GET | `/health` | Check the API, database and Groq configuration | 200 |
| POST | `/api/v1/complaints` | Classify and save a complaint | 201 |
| GET | `/api/v1/complaints` | List and filter stored complaints | 200 |
| GET | `/api/v1/complaints/{complaint_id}` | Retrieve one complaint by ID | 200 |
| POST | `/api/v1/tools/execute` | Select a tool or return a direct decision | 200 |

## Task 1 · Intelligent Maintenance Agent

Submit a description of up to 2,000 characters. Groq returns a classification using a strict JSON schema. Pydantic validates the response before SQLAlchemy writes the record. An invalid model response leaves the database unchanged.

**Request** · `POST /api/v1/complaints`

```json
{
  "complaint": "The conveyor motor is producing sparks and smoke."
}
```

**Example response** · `201 Created`

```json
{
  "id": 1,
  "complaint": "The conveyor motor is producing sparks and smoke.",
  "category": "Electrical",
  "priority": "High",
  "reason": "Sparks and smoke indicate an electrical fault and safety hazard.",
  "created_at": "2026-12-24T09:33:01.484543Z"
}
```

Categories are `Electrical`, `Mechanical`, `Sensor` and `Unknown`. Priorities are `Low`, `Medium` and `High`. A vague complaint can receive `Unknown` while still being prioritized according to the reported severity.

To verify persistence, retrieve the returned ID or filter the list.

```http
GET /api/v1/complaints/1
GET /api/v1/complaints?category=Electrical&priority=High&page=1&page_size=10
```

The list returns `items`, `total`, `page` and `page_size`. The default page size is 10 and the maximum is 100.

[Classification assumptions](opsflo-ai-assignment/documentation/assumptions.md) · [Complaint examples](opsflo-ai-assignment/samples/task1/)

## Task 5 · Structured Tool Calling

Groq selects a function using native tool calling with `tool_choice="auto"`. The application checks the function name against an allow-list and validates the arguments before running at most one tool per request.

| Function | Required arguments | Operation |
| --- | --- | --- |
| `calculate_downtime` | `hours`, `cost_per_hour` | Multiply hours by the hourly cost |
| `estimate_repair_cost` | `parts_cost`, `labor_cost` | Add parts and labor costs |
| `generate_summary` | `report_text` | Summarize the supplied report through Groq |

**Request** · `POST /api/v1/tools/execute`

```json
{
  "query": "Calculate downtime cost for 5 hours at 2000 per hour."
}
```

**Example response** · `200 OK`

```json
{
  "status": "success",
  "selected_tool": "calculate_downtime",
  "arguments": {
    "hours": 5,
    "cost_per_hour": 2000
  },
  "result": {
    "total_cost": 10000
  },
  "message": "The total downtime cost is 10000."
}
```

Python uses decimal arithmetic and rounds costs to two decimal places. Supply each numeric value in digits and use the same currency throughout a request.

### Additional queries to try

Replace the value of `query` in the request above.

| Query | Expected behavior |
| --- | --- |
| Estimate repair cost with parts costing 5000 and labor costing 3000. | `estimate_repair_cost` returns 8000 |
| Summarize this report: Replaced a worn belt and tested the conveyor. | `generate_summary` returns a short summary |
| Calculate downtime cost for 5 hours. | `clarification_needed` asks for the hourly rate |
| Calculate downtime cost for -5 hours at 2000 per hour. | HTTP 422 with `invalid_tool_arguments` |
| What is the capital of France? | `no_tool` with no function execution |

### Recovery and audit logging

If Groq rejects tool selection with a recognized HTTP 400 error or returns a malformed direct reply, the service makes one separate classification request with tools disabled. This path can request clarification, reject invalid input or decline an unrelated query. It cannot execute a function or report a fabricated calculation.

The service writes a JSON Lines record to `logs/audit.jsonl` for each request handled by the tool service. Records include the request ID, model decision, arguments, result, final response and duration. Successful HTTP responses include an `X-Request-ID` header for tracing.

[Tool examples](opsflo-ai-assignment/samples/task5/) · [Mock audit record](opsflo-ai-assignment/samples/task5/audit_sample_mocked.jsonl) · [Tool registry](opsflo-ai-assignment/app/task5_tool_calling/registry.py)

## Testing

**Recorded results · 25 December 2026 · Windows · Python 3.11.9**

| Suite | Passed | Coverage |
| --- | ---: | --- |
| Offline | 73 | Validation, SQLite persistence, tool execution, simulated provider failures and audit logging |
| Live Groq | 10 | Four classification cases, three tool selections and three edge cases |
| **Total across both runs** | **83** | **0 failures** |

The results above are from separate local runs. Live tests use temporary storage, make real Groq requests and consume API quota. The API server can remain stopped during testing.

**Offline suite**

```sh
python -m pytest -m "not live" -q
```

**Live Groq suite · Windows PowerShell**

```powershell
$env:RUN_LIVE_TESTS = "1"
python -m pytest -m live -v
Remove-Item Env:RUN_LIVE_TESTS
```

**Live Groq suite · macOS or Linux**

```bash
RUN_LIVE_TESTS=1 python -m pytest -m live -v
```

Without the opt-in flag, the default test run skips the ten live cases. The [sample files](opsflo-ai-assignment/samples/) use mocked responses so they remain reproducible.

## Configuration

The [environment template](opsflo-ai-assignment/.env.example) lists all settings. Paths are relative to the application directory.

| Variable | Default | Purpose |
| --- | --- | --- |
| `GROQ_API_KEY` | Unset | Authenticate live Groq requests |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Model for classification and tool calling |
| `DATABASE_URL` | `sqlite:///./opsflo.db` | Complaint storage |
| `AUDIT_LOG_PATH` | `logs/audit.jsonl` | Tool execution records |
| `LOG_LEVEL` | `INFO` | Application log level |
| `GROQ_TIMEOUT_SECONDS` | `20` | SDK request timeout in seconds |
| `GROQ_MAX_RETRIES` | `2` | SDK retry limit for transient failures |

## Design notes

The two workflows share a [Groq client](opsflo-ai-assignment/app/shared/groq_client.py). FastAPI routers handle HTTP requests, services coordinate each workflow, and the complaint repository handles SQL operations.

```mermaid
flowchart TD
    API[FastAPI] --> C[Complaint service]
    API --> T[Tool service]
    C --> G[Groq classification]
    G --> V[Validate category and priority]
    V --> DB[(SQLite)]
    T --> S[Groq tool selection]
    S --> D[Direct decision]
    S --> A[Validate tool and arguments]
    A --> F[Cost calculation or report summary]
    D --> L[JSONL audit log]
    F --> L
```

This assessment runs locally. The API has no authentication or rate limiting. Audit redaction is pattern-based and logs may retain report text. Use synthetic maintenance data for demonstrations. Summaries can omit context, so reviewers should check the source report before acting on one.

- [Architecture and data flow](opsflo-ai-assignment/documentation/architecture.md)
- [Trade-offs and limitations](opsflo-ai-assignment/documentation/tradeoffs.md)
- [Production improvements](opsflo-ai-assignment/documentation/production_improvements.md)
- [Test suite](opsflo-ai-assignment/tests/)

**Author** · [Omprakash Karri](https://github.com/OMPRAKASHKARRI)
