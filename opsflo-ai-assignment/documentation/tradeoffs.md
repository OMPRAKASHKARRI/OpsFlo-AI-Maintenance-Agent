# Trade-offs and limitations
| Choice | Benefit | Cost |
|---|---|---|
| LLM classification | handles varied wording | network, cost, not perfectly repeatable |
| SQLite, create_all | no server or migration setup | limited concurrent writes, no schema versioning |
| Synchronous endpoints | simple code | each Groq call occupies a worker thread |
| One tool per request | bounded, predictable | no multi-step requests |
| Digit grounding check | blocks invented values | rejects number words, "5k", or an implied zero |
| Figure check on model text | result cannot be altered | a harmless rephrasing may fall back to a template |
| SDK retries | little code | worst-case latency is several timeouts |

Other limitations: no authentication or rate limiting on this API; Task 5 summaries are checked
for added numbers but not for every added claim; redaction is pattern-based; audit logs are not
rotated and contain query text; prompt-injection defences reduce risk but cannot remove it.
