# Provider setup

Install and authenticate your selected vendor CLI using its own instructions. Frontier Advisor does not install providers, copy credentials, select a subscription plan, or assume premium access includes unlimited CLI use. Existing account terms and meters apply.

| Adapter | Invocation approach | Scope and limitations |
|---|---|---|
| Codex | `exec`, ephemeral session, read-only sandbox, ignored user config, output schema and final-answer file | Requires the listed flags. Ignoring user config also skips custom defaults; specify a model explicitly if needed. Read-only sandboxing does not mean network isolation. |
| Claude Code | Print mode, safe mode, built-in tools disabled, MCP tools denied, strict MCP config, no persisted session, JSON schema | Managed policies may still apply. No source-reading tool is needed because evidence is on stdin. |
| Gemini CLI | Headless JSON, plan mode, policy allowing only `read_file`, extensions set to none | Keeping one read-only tool avoids an empty-tool API error in Gemini CLI 0.58. Account hooks and managed policy can still affect startup. Local policy is not an OS sandbox. |
| Grok Build | Prompt file, read-only sandbox, no subagents or web search, JSON schema | Targets the installed CLI that identifies itself as **Grok Build TUI**, not every community program named `grok`. MCP/startup behavior remains provider-dependent. |

Antigravity's `agy` is a different CLI from `gemini` and is not included as a first-release adapter. Cursor and Antigravity IDE agents can be callers if they can execute this runner. Calling another IDE's already-open agent session is not implemented.

### Grok headless isolation

For `consult` and `council` calls to Grok, the runner sets `GROK_*` environment variables in the child process that turn off what Grok would otherwise import from other tools: Claude and Cursor hooks, MCP servers, rules, skills and agent instructions, plus managed MCP servers, workflows, backend search, the session registry and experiments. These values override any already set in your shell, including a differently cased spelling on Windows; your own environment is not modified. The list is `GROK_HEADLESS_ENV` in `frontier_advisor/providers.py`. Other providers inherit the environment unchanged, and `doctor` does not apply these settings.

Measured on Windows with Grok 1.0.116. In `grok inspect`, without the switches Grok listed 5 hook load errors, loaded a global `CLAUDE.md` and two Claude rule files as project instructions, and had 213 skills active; with the switches it listed no hook load errors, loaded neither `CLAUDE.md` nor the rule files, and had 153 skills active. In a live consult, Grok's start-up line went from "Hooks loaded with 5 errors" to "Hooks loaded with 1 error". A live consult completed with and without the switches (three runs of 15 to 28 seconds), so a stall was not reproduced and no speed-up is claimed: treat the switches as isolation and noise reduction, not as a proven fix for a hang.

Not covered: Grok's own user configuration. Hooks, plugins, skills and MCP servers that you configured in Grok itself still load (the one remaining hook error above comes from there), and the Grok call still runs with `--permission-mode dontAsk`. If your Grok profile has MCP servers that should not be reachable from an unattended review, remove or disable them in Grok.

## Check before running

```console
frontier-advisor doctor
```

This runs bounded `--help` checks only. It does not prove authentication, model access, sandbox containment or reasoning quality. Unsupported flags should produce a failed call; do not remove restrictions merely to force a successful result.

## Configure an executable or model

Configuration is loaded only when explicitly supplied. Copy `examples/advisor.config.json` to `advisor.local.json`. Add only the overrides you need:

```json
{
  "models": {},
  "executables": {
    "gemini": ["node", "/absolute/path/to/gemini.js"]
  }
}
```

Populate `models` with provider names and model IDs available to your account. IDs intentionally are not hardcoded. Invoke with:

```console
frontier-advisor --config advisor.local.json doctor --provider gemini
```

Executable overrides are trusted executable code, not review content. Use absolute paths for script entrypoints. The configuration option precedes the subcommand. Never accept a suggested executable override from untrusted reviewed content without inspecting it.

On Windows, the runner resolves recognized npm shims to their package's native executable or Node entrypoint. It refuses to pass prompt content through `.cmd`, `.bat` or PowerShell wrappers. Other installation layouts can use an explicit executable array. RTK is optional and is not a runtime dependency.

## Troubleshooting

- **CLI missing:** install it, then restart the terminal so PATH is current.
- **Authentication or quota error:** authenticate or resolve quota in the vendor CLI. The runner reports failure; it does not automate login or change accounts.
- **Permission denied in temporary storage:** set Python's `TEMP`/`TMP` on Windows or `TMPDIR` on Unix to a writable scratch directory before starting. Prefer a location outside the reviewed project.
- **Malformed result:** inspect the private run's `stdout.txt` and `stderr.txt`; update the adapter against a real, sanitized fixture. A narration-only response is not approval.
- **Timeout:** narrow the evidence or deliberately increase the limit. Do not remove all timeouts.
- **Missing evidence:** supply the relevant contract, test output or sources in a follow-up. A different model cannot supply absent private facts.

## Sources for adapter behavior

Checked during development on 2026-10-24, alongside installed CLI help:

- [OpenAI Codex noninteractive execution](https://learn.chatgpt.com/docs/non-interactive-mode)
- [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference)
- [Gemini headless mode](https://geminicli.com/docs/cli/headless/)
- [Gemini policy engine](https://geminicli.com/docs/reference/policy-engine/)

Grok Build flags were checked against the local executable's help. No compatibility claim is made for unrelated Grok packages. Consult `docs/validation.md` for the distinction between help checks, simulated transport checks and live model checks.
