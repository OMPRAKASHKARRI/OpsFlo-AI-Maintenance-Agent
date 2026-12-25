# Architecture

```mermaid
flowchart LR
  A[POST complaint] --> B[Pydantic input check]
  B --> C[Groq: strict JSON schema]
  C --> D[Pydantic output check]
  D --> E[Repository] --> F[(SQLite)]
  E --> G[JSON response]
```

```mermaid
sequenceDiagram
  participant U as User
  participant A as API
  participant G as Groq
  participant P as Python tool
  U->>A: query
  A->>G: messages + tool schemas (auto)
  G-->>A: tool call, direct reply or error
  alt Rejected selection or malformed direct reply
    A->>G: classify only, no tools
    G-->>A: strict decision
    A-->>U: audited decision or error
  else Direct reply
    A-->>U: audited decision
  else Native tool call
  A->>A: allow-list, JSON parse, strict validation, grounding
  A->>P: execute
  P-->>A: result
  A->>G: tool result (tool_choice none)
  G-->>A: sentence
  A->>A: check figures, write audit line
  A-->>U: structured response
  end
```

Routers handle HTTP, services hold workflow, the repository holds SQL, and
`shared/groq_client.py` is the only code that uses the SDK. The LLM is injected into
`create_app`, which is how tests replace it.
