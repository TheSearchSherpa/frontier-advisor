# Version 0.1 preview

First public preview of Frontier Advisor: a portable skill and local CLI runner for independent advice through installed Codex, Claude Code, Gemini CLI and compatible Grok Build CLIs.

Includes selective consultation, explicit council mode, frozen evidence packets, structured findings, bounded fallback, deadlines, changed-input detection and two-round review/fix chains. The builder remains responsible for edits and verification.

The repository includes setup instructions, an offline simulation, a small live-review example, workflow profiles and a website/video demonstration kit. Source is MIT licensed and the Python runtime has no third-party dependencies.

31 automated checks passed locally on Windows. Codex, Claude and Gemini completed live example reviews. Grok's live response validates with the corrected envelope parser and is covered by a sanitized fixture. Two rounds of external source review identified issues that were fixed with regression tests; the final fixes have test verification rather than another model approval. See the validation record and GitHub Actions for detailed coverage and platform results.

This preview does not claim universal token savings, complete process isolation or better reasoning accuracy than other review systems. CLI configuration and system context can dominate usage even for a small evidence packet. Existing provider account limits and billing still apply.

Download the source archive for the complete runner, skill and examples. The separate skill ZIP contains instructions and platform notes only; install the runner and provider CLI separately.
