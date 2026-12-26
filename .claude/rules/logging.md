---
paths:
  - "src/**/*.py"
---

# Logging

- `game.log` gets only critical errors (exceptions of the mod with their tracebacks), each one every time it happens; no line at the start, no warnings, no info.
- Everything else goes to the trace, written with the `debug` setting (`docs/architecture.md`, Files).
- Diagnostic logs only when the user asks for them, for the time of the check; remove them when the check is done.
