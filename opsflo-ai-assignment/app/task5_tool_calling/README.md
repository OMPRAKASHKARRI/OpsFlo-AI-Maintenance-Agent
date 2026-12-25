# Task 5: Tool Calling
Groq picks a tool (`tool_choice="auto"`). The name is checked against `registry.py`, arguments
are validated by the Pydantic model, Python calculates, and the result goes back to Groq to be
phrased. If the reply changes a figure, a template message is used. Every request is audited.
