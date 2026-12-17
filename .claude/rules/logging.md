---
paths:
  - "src/**/*.py"
---

# Logging

- Keep logs minimal: only critical places. The mod logs one line when it starts and then only failures: warnings and errors with their tracebacks (`docs/architecture.md`, Logging).
- No info lines about the normal flow: calls, events, states, values.
- Diagnostic logs only when the user asks for them, for the time of the check; remove them when the check is done.
- Version 2 (`sagtary_armor_hits_v2`): `game.log` gets only critical errors (exceptions of the mod), each one every time it happens; no line at the start, no warnings, no info. Everything else goes to its trace, written with the `debug` setting.
