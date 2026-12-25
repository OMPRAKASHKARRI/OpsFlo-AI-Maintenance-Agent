# Task 5: Tool Calling
Groq picks a tool (`tool_choice="auto"`). The name is checked against `registry.py`, arguments
are validated by the Pydantic model, Python calculates, and the result goes back to Groq to be
phrased. If the reply changes a figure, a template message is used. Every request is audited.

The model can also return a direct decision for missing, negative or unrelated inputs.
A rejected tool selection (certain HTTP 400 codes) or malformed direct reply triggers
one separate strict JSON classification call without tools. Only a clarification,
invalid argument or out-of-scope decision can be returned from recovery. A valid
operation without a native call still fails with HTTP 502. This costs one extra
request on the recovery path. The SDK logs a sanitized provider code.

The numeric check preserves signs and counts repeated values. It assumes plain
decimal input and cannot tell whether a number represents an asset ID or a cost.
The report must be copied from the query. Final wording falls back to the Python
template whenever the model's wording differs from that template.
