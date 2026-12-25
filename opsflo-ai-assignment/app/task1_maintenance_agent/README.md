# Task 1: Maintenance Agent
Validate complaint, call Groq with a strict JSON schema, validate with Pydantic, store, return.
Criteria are in `prompts.py` and `documentation/assumptions.md`. Invalid model output or a Groq
failure returns an error and stores nothing.
