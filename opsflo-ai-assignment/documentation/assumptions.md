# Assumptions

## Category
| Category | Use when |
|---|---|
| Electrical | power, wiring, motor electrical faults, sparks, smoke |
| Mechanical | belts, bearings, gears, jams, leaks, noise, vibration |
| Sensor | a sensor, its reading or its own cable has failed |
| Unknown | the text does not identify the kind of fault |

Two candidates: choose the stated root cause.

## Priority
| Priority | Rule |
|---|---|
| High | safety hazard, equipment stopped, serious overheating (safety overrides) |
| Medium | runs abnormally; also when severity cannot be judged |
| Low | cosmetic or explicitly slight, with normal operation |

## Decisions
- Conveyor noise is Medium (it may worsen). "Slight" noise with normal operation is Low.
- Overheating with no cause is Unknown / High: the hazard is clear, the fault type is not.
- Complaint limit 2000 characters, report 8000, query 10000.
- One tool per request, because the response has one `selected_tool`.
- No currency is assumed. Money is rounded half-up to 2 decimals.
- Numeric tool values must appear as digits in the query ("five hours" asks for clarification).
