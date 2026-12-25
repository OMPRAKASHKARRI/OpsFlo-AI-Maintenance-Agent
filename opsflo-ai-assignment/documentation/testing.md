# Testing
Offline tests use a fake model (and simulated SDK errors). They verify validation, storage,
tool execution, error mapping and audit logging. They do **not** show how accurately Groq
classifies or selects tools.

Recorded result (Python 3.11, Linux): 59 passed, 9 live tests skipped.

Live tests (`tests/test_live_groq.py`) have **not been run**. Run them with your key and
record the outcome here.

Known warning: Starlette deprecates `httpx` for its test client. Tests are unaffected.
