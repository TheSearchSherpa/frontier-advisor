# Validation record and benchmark plan

This is a preview, with checks performed on Windows on 2026-10-24 using Python 3.12. Provider smoke tests used the intentionally faulty public shipping example, not private project code.

## Checked behavior

- 31 automated tests passed locally. Subprocess tests cover all four adapter transports, fallback limits, empty/malformed output, nonzero exit codes, output limits, deadlines, stale inputs, context limits, root escape rejection, council disagreement and bounded follow-up rounds.
- CLI help compatibility checks passed for installed Codex 0.162.1, Claude Code 2.1.285, Gemini CLI 0.58.0 and Grok Build 1.0.67.
- Live Codex and Claude calls returned valid findings about the inclusive $50 boundary.
- Gemini initially failed with an upstream empty-tool request error. Allowing the read-only `read_file` tool while denying other tools resolved that error; the next live call returned a valid boundary finding.
- Grok returned a valid finding in `structuredOutput`, a camelCase envelope the first parser did not handle. The corrected parser validates that saved live response. A sanitized fixture preserves this compatibility case; it excludes session IDs, local paths and private reasoning traces.
- The portable skill passed the skill validator, and its exported files match the canonical source byte for byte.
- A wheel built successfully and installed into an isolated test directory. Runtime dependencies are empty; building a package uses setuptools.

An independent Claude source-review attempt exceeded its 120-second limit and was correctly recorded as incomplete, not approved. A subsequent Codex review found startup-cancellation cleanup, symlink freshness and finding-limit inconsistencies. Its second round identified duplicate-alias freshness and exceptional cleanup after parent exit. These findings were corrected and covered by regression tests, including a real child process and actual symlink retargets. The two-round advisor budget ended there; the final corrections have test verification, not a subsequent model approval. Smoke tests and fixture tests do not establish a comprehensive security audit or universal provider compatibility. Hosted CI is configured for three operating systems; check its actual results before claiming cross-platform validation.

## Usage observations

For the same 463-byte evidence selection, the generated prompt was 2,332 UTF-8 bytes. Observed CLI usage was much larger and differed across providers:

| Provider | Observed input reporting |
|---|---|
| Codex | 24,322 input tokens |
| Claude | 2 input tokens plus 3,736 cache-creation input tokens |
| Gemini | 26,345 input tokens |
| Grok | 61,038 input tokens plus separately reported cache fields |

These are individual observations with provider defaults and different accounting conventions, not a controlled ranking. Do not interpret Claude's `input_tokens: 2` as the total context cost. Never add overlapping aggregate and per-model counters. Provider system context, installed configuration and tool descriptions can dominate a small review packet.

The current efficiency mechanisms are selective consultation, bounded evidence, no extra model to relay output, and limited rounds. They do not eliminate provider startup context or guarantee a particular saving.

## Measure before claiming superiority

Use a versioned set of tasks spanning code defects, architecture trade-offs, portable skills and source-supported content. Keep the same artifact and acceptance criteria across:

1. Builder alone.
2. One independent reviewer.
3. Two independent council members.
4. A pinned Claudex Loop workflow where applicable.

Record correct findings, false positives, missed defects, successful fixes, wall time, interventions and provider-reported usage including cache categories. Preserve model/version/settings and missing measurements. Repeat tasks and blind outcome judging where practical. Publish failures as well as successes. Do not infer broad superiority from the shipping example.
