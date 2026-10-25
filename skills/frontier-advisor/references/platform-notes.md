# Platform notes

Install the runner from the Frontier Advisor repository with `python -m pip install -e .`, or run `python -m frontier_advisor` from its clone. Python 3.10+ is required. The runtime has no third-party Python dependencies.

Install and authenticate the chosen provider CLI separately. Run `frontier-advisor doctor --provider codex` (or claude, gemini, grok). This checks command flags, not authentication or model quality. Use the repository's `docs/providers.md` for supported versions and restrictions.

## Skill placement

Copy this entire skill folder, including references, into a skill directory supported by the host. Common locations are `~/.claude/skills/frontier-advisor` for Claude Code and `~/.agents/skills/frontier-advisor` for compatible shared discovery. Confirm discovery in the host; paths and feature support vary. For tools without skill discovery, paste the session directive from the repository README and provide the runner location.

On the author's workstation, the shared skills repository is canonical. Edit that source and export it into the public repository. Do not edit profile-linked copies or replace real profile directories.

## Shell portability

The runner constructs argument arrays without a shell and supplies stdin or a prompt file. Do not add Bash redirection to PowerShell commands. Quote paths with spaces using the caller's shell syntax. RTK is optional, not required by this package.

On Windows, recognized npm launchers resolve to native executables or Node entrypoints. Unsupported layouts need an explicit trusted executable array in a local configuration file. Configuration is loaded only with `--config FILE`, before the subcommand. Do not auto-load a project's executable configuration as trusted code.

## Providers and limits

Codex, Claude Code, Gemini CLI and the compatible Grok Build CLI are adapters. Antigravity and Cursor may call the runner as hosts; their open sidebar conversations are not automatically connected. Antigravity agy is distinct from Gemini CLI and is not a v0.1 adapter.

Provider model access, account limits and billing remain with that CLI. There is no shared subscription pool. Model IDs are optional per-provider configuration, not hardcoded defaults.

Default limits are two attempts per invocation, 120 seconds per attempt, 240 seconds per invocation, 32 KiB evidence, and two rounds per follow-up chain. These are not hard token or dollar caps. Reviews receive frozen text packets in separate temporary directories; provider read-only flags and tool restrictions are not a universal OS or network sandbox.
