# Frontier Advisor

Let your building agent ask another AI model for a focused second opinion through the CLIs already installed on your computer.

Claude Code can consult Codex. Codex can consult Claude, Gemini CLI, or a compatible Grok Build CLI. Any IDE agent that can run a local command can use the same runner. One advisor is the default; a council is an explicit option.

**Version 0.1 is a local-first preview.** It is a review assistant, not an autonomous deployment tool. Provider availability, model access, billing and rate limits remain with your installed CLIs and accounts.

## Start here

Requires Python 3.10+ and at least one installed, authenticated provider CLI. No Python runtime dependencies. Download this repository as a ZIP or clone it, then open a terminal in its folder.

```console
git clone https://github.com/TheSearchSherpa/frontier-advisor.git
cd frontier-advisor
```

Try the offline demonstration first; it uses simulated responses and no credentials:

```console
python scripts/offline_demo.py
```

Check your chosen CLI without calling a model:

```console
python -m frontier_advisor doctor --provider codex
```

Run the deliberately small shipping example:

```console
python -m frontier_advisor consult --brief examples/brief.md --file examples/shipping.py --provider codex
```

The example contains a boundary error at exactly $50. This command sends the example packet to your selected provider and consumes that provider's usage allowance. Substitute `claude`, `gemini`, or `grok` after checking [provider compatibility](docs/providers.md).

For a command available from other project directories:

```console
python -m pip install -e .
frontier-advisor doctor --provider claude
```

If Python is named `python3` or `py` on your computer, use that executable instead. Windows Store aliases that do not launch Python must be replaced with an actual installed Python interpreter.

## Give it to your building agent

Copy the [portable skill](skills/frontier-advisor/SKILL.md) and its `references` folder into your agent's skill directory, or paste this instruction into an ongoing session:

> Use Frontier Advisor at meaningful decision or review checkpoints. Make routine implementation decisions yourself. Write a concise brief with the question, constraints and verification already performed. Send only the relevant evidence files. Ask one independent provider first, verify its findings, and keep building within my existing authorization. Use a council only for material uncertainty. Recheck fixes with `--follow-up` pointing to the previous result. Stop when the review budget is exhausted; report unresolved findings rather than restarting the chain.

The runner must also be installed or callable from the clone. Copying the skill alone does not install Python or any provider CLI. See [platform notes](skills/frontier-advisor/references/platform-notes.md).

## Review your own work

Write a brief describing the outcome you need, relevant constraints, and what has already been tested. Explicitly select text files; nothing recursively uploads your repository.

```console
frontier-advisor consult --root /path/to/project --brief /path/to/review-brief.md --file src/checkout.py --file tests/test_checkout.py --provider codex --provider claude
```

Here Claude is a fallback only if the Codex call fails, times out, or returns an invalid result. A valid negative or insufficient-evidence review stops the chain. The runner never keeps asking models until one approves.

For a decision that needs two independent opinions:

```console
frontier-advisor council --brief decision.md --profile architecture --provider codex --provider claude --max-calls 2
```

Council calls run sequentially in v0.1. Each receives the same evidence without the other's answer. Disagreement remains visible; a majority cannot erase a finding. Different CLI names alone do not prove different underlying model families.

After the builder verifies and fixes a finding:

```console
frontier-advisor consult --brief review-brief.md --file src/checkout.py --provider codex --follow-up .frontier-advisor/PREVIOUS-RUN/result.json
```

Copy the actual previous path from `run_directory`. The default chain allows two rounds, including the initial review. Unchanged evidence and exhausted round budgets are rejected. Keep follow-up runs in that chain rather than issuing fresh reviews to bypass its limit.

## What it enforces

- Selected UTF-8 evidence is captured once and hashed. Each result must identify that packet. Changed source files are detected before returning.
- Default limits: 32 KiB evidence, two provider attempts per invocation, 120 seconds per call, 240 seconds per invocation, and two rounds per review/fix chain. Cleanup can add a few seconds.
- A failed, blank, oversized, malformed or mismatched response cannot approve a review.
- JSON results distinguish completed advice, changes required, incomplete review and stale evidence.
- The runner never applies patches, evaluates returned commands, resumes an unrelated session, or deploys anything.
- Prompt and result files are saved under `.frontier-advisor/`, excluded by this repository's `.gitignore`. Add that ignore rule to other projects too.

Use `--dry-run` to inspect the packet without a model call. Paths supplied with `--file` must resolve inside `--root`; symlink escapes are rejected. The brief may be outside the root. Empty briefs, binary data and oversized inputs are rejected rather than silently truncated.

These are context-byte and call limits, **not a guaranteed token or dollar budget**. Provider system prompts, reasoning and runtime behavior can add usage. Reported usage is preserved where available; missing usage and unobserved effective model IDs remain null.

## Outcomes

| Status | Exit | Meaning |
|---|---:|---|
| `APPROVED` | 0 | Valid review found no actionable issue in the supplied scope |
| `DRY_RUN` | 0 | Packet created; no advisor invoked |
| `CHANGES_REQUIRED` | 2 | At least one valid review contains findings to investigate |
| `INCOMPLETE` | 3 | Failed calls, missing evidence, or incomplete council |
| `STALE` | 3 | Selected inputs changed during review |
| `CONFIGURATION_ERROR` | 4 | Invalid arguments, inputs or configuration |

Approval is advisory. The builder still checks the finding, tests the result, and respects the user's authorization.

## Documentation

- [Provider setup and limitations](docs/providers.md)
- [Code, content, skills and Cloudflare workflows](docs/workflows.md)
- [Architecture and trust boundaries](docs/design.md)
- [Validation and benchmark plan](docs/validation.md)
- [Website and video demonstration kit](docs/launch-kit.md)
- [Contributing](CONTRIBUTING.md)

## Development

```console
python -m unittest discover -s tests -v
```

CI is configured for Windows, macOS and Linux with Python 3.10 and 3.13. Configuration of CI is not evidence that each hosted job has passed; see the validation record for actual checks.

## Background and license

Inspired by repeated cross-agent review workflows and the approachable build/review loop in [Chase AI's Claudex Loop](https://github.com/chaseai-yt/claudex-loop). This implementation was written independently; it does not copy Claudex source. Its aim is explicit limits, portable invocation and accountable evidence, not an unmeasured claim of better model accuracy.

MIT licensed. Not affiliated with or endorsed by the named model providers.
