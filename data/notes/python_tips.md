# Python Tips

## REST APIs
- Use `requests` or `httpx` to call REST APIs; always check status codes and handle timeouts.
- Design endpoints around resources (nouns) and use HTTP methods (`GET`, `POST`, `PUT`, `DELETE`) consistently.
- For Flask/FastAPI services, return clear JSON error payloads and validate input data early.

## JSON Handling
- Use `json.loads()` / `json.dumps()` for strings and `json.load()` / `json.dump()` for files.
- Prefer explicit schemas (e.g., Pydantic) when parsing JSON from external APIs to avoid brittle code.
- Keep JSON outputs stable and human-readable by using indentation and predictable key names.

## AI Agents
- Give agents a small set of well-documented tools with clear input/output contracts.
- Use a tool-calling loop with a max-steps limit to prevent runaway behavior.
- Log each tool call and result so agent decisions are traceable and easy to debug.
