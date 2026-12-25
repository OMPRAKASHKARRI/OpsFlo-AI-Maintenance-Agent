# Testing
Offline tests use a fake model (and simulated SDK errors). They verify validation, storage,
tool execution, error mapping and audit logging. They do **not** show how accurately Groq
classifies or selects tools.

Recorded result (Python 3.12, Linux): 73 passed, 10 live tests skipped.

Live tests (`tests/test_live_groq.py`) have **not been run**. Run them with your key and
record the outcome here.

Known warning: Starlette deprecates `httpx` for its test client. Tests are unaffected.

The new tests simulate a Groq HTTP 400 during tool selection. They verify all three
edge cases, redaction, a single recovery attempt, and rejection of fabricated results.
The historical HTTP logs did not include a provider error code, so the simulated
tool_use_failed code is a test assumption. Use the live tests to confirm real behavior.
