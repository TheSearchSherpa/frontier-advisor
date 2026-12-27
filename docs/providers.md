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

### Grok tool limits

The evidence is inlined in the prompt, so a Grok review needs no tool. The Grok call passes `--tools todo_write --disallowed-tools search_tool,use_tool --deny "MCPTool(*)"` (`GROK_TOOL_LIMITS` in `frontier_advisor/providers.py`):

- `--tools` is an allowlist of built-in tools. An empty value does not narrow anything, so it names `todo_write`, which only edits an in-session checklist. This removes the shell, file read, write and edit, scheduler, media and other built-in tools.
- `search_tool` and `use_tool` are how Grok discovers and calls MCP tools. The allowlist does not remove them, so they are removed by name.
- The deny rule refuses any MCP tool call that is still attempted. In Grok, deny wins over allow and over auto-approval.

`doctor` reports Grok as incompatible when its help lacks any of these three flags. For every provider, `doctor` matches whole option names in the help text, so a longer option such as `--deny-list` does not satisfy `--deny`.

Measured on Windows with Grok 1.0.116, using the runner's exact flags and a prompt that asks for a shell command writing a file. Without the limits Grok had 24 built-in tools (shell, file write and edit among them), ran the command and the file was created; a separate probe also reached a configured browser MCP server through `use_tool`. With the limits the only built-in tool was `todo_write`, the file was not created, and no MCP call was made. On that machine Grok also printed that `--sandbox read-only` is not enforced on the platform, so do not rely on the sandbox flag for containment there. A live consult with the limits returned a valid structured review in 11 seconds.

Not covered: Grok's own user configuration still loads. Hooks, plugins and skills that you configured in Grok itself still load (the one remaining hook error above comes from there), and Grok still starts its configured MCP server processes and lists their tools; the limits above stop the review from calling them, not from starting them. The call still runs with `--permission-mode dontAsk`, which headless Grok needs to finish without a prompt. If an MCP server should not even start during an unattended review, remove or disable it in Grok.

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
