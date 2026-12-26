---
paths:
  - "src/gui/mods/sagtary_armor_hits/**/*.py"
  - "src/gui/mods/mod_sagtary_armor_hits.py"
  - "tests/**/*.py"
  - "tools/**/*.py"
---

# Python style

- PEP 8, checked by `flake8`; lines up to 99 characters. Modules, functions, methods and fields `snake_case`, classes `CapWords`, constants `UPPER_CASE`.
- Names of the client (`arenaUniqueID`, `showDamageFromShot`) only in `game/`, the stubs of the client in `tests/` and the tools that read its raw calls.
- The keys of the JSON files are the names of the Python fields: one name for a field, no table of names. The one exception is `config.json`: its keys are camelCase, as the versions before 2.0.0 wrote them, made from the field name in `storage/json_settings.py`.
- `from __future__ import absolute_import, division, print_function` in each module, no `unicode_literals`. Syntax common to Python 2 and 3.
- Explicit relative imports inside the package. Which part may import which: the table in `tests/architecture/test_imports.py`.
- `try/except` only in `game/error_boundary.py` and the entry module. A normal case (no settings file, results without a battle) is an `if`; everything else is an exception.
- Importing a module only defines names. No global objects, no singletons: `app.py` makes everything.
- Values that do not change are `namedtuple` with `models/record.py`'s `Record`; interfaces are abstract classes (`abc.ABCMeta`).
- Public classes and functions have a docstring (PEP 257): what it does, not how.
