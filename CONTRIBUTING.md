# Contributing

Run `python -m unittest discover -s tests -v`. Runtime code uses the Python standard library. Keep provider-specific flags and decoding in `providers.py`; keep prompt content out of shell command strings.

For a new adapter, include official documentation or verified CLI help, sanitized output fixtures, tests for nonzero exits, blank/malformed output, timeout and verdict parsing. Declare platform and authentication assumptions. Do not silently weaken permissions to obtain a successful call.

The exported `skills/frontier-advisor` folder is maintained from the author's canonical shared-skill source. For this checkout, update that source and run `scripts/export_skill.py --source PATH`. Outside the author's environment, contributors can propose changes to the packaged skill; maintainers reconcile them into the canonical source before exporting again.

Report reproducible bugs with versions and sanitized examples. Never include credentials, private run packets or raw account logs in an issue.
