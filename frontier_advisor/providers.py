"""Small provider adapters. No model IDs or subscription assumptions baked in."""
import json
import os
from pathlib import Path
import shutil
from .contract import parse_json

PROVIDERS = ("codex", "claude", "gemini", "grok")
PACKAGES = {"codex": "@openai/codex", "claude": "@anthropic-ai/claude-code", "gemini": "@google/gemini-cli"}
REQUIRED = {
    "codex": ["--ephemeral", "--output-schema", "--ignore-user-config", "--sandbox"],
    "claude": ["--safe-mode", "--tools", "--strict-mcp-config", "--json-schema", "--no-session-persistence"],
    "gemini": ["--approval-mode", "--policy", "--output-format", "--extensions"],
    "grok": ["--prompt-file", "--sandbox", "--no-subagents", "--disable-web-search", "--json-schema",
             "--tools", "--disallowed-tools", "--deny"],
}
# The evidence is in the prompt, so a Grok review needs no tool. --tools is an allowlist that
# an empty value does not narrow, so it names one inert built-in; search_tool and use_tool are
# how Grok reaches MCP servers and stay available unless removed by name; the deny rule
# refuses any MCP tool call that is still attempted.
GROK_TOOL_LIMITS = ["--tools", "todo_write", "--disallowed-tools", "search_tool,use_tool",
                    "--deny", "MCPTool(*)"]
# Headless Grok otherwise loads the user's Claude and Cursor hooks, rules, skills, agent
# instructions and MCP servers into the review: slower, noisier and not independent.
GROK_HEADLESS_ENV = {
    "GROK_DISABLE_EXPERIMENTS": "1",
    "GROK_SESSION_REGISTRY": "0",
    "GROK_BACKEND_SEARCH": "0",
    "GROK_WORKFLOWS": "0",
    "GROK_MANAGED_MCPS_ENABLED": "0",
    "GROK_CLAUDE_HOOKS_ENABLED": "0",
    "GROK_CLAUDE_MCPS_ENABLED": "0",
    "GROK_CLAUDE_RULES_ENABLED": "0",
    "GROK_CLAUDE_SKILLS_ENABLED": "0",
    "GROK_CLAUDE_AGENTS_ENABLED": "0",
    "GROK_CURSOR_HOOKS_ENABLED": "0",
    "GROK_CURSOR_MCPS_ENABLED": "0",
    "GROK_CURSOR_RULES_ENABLED": "0",
    "GROK_CURSOR_SKILLS_ENABLED": "0",
    "GROK_CURSOR_AGENTS_ENABLED": "0",
}


def provider_env(provider, base_env=None):
    """Return an isolated environment copy for Grok, or None to inherit unchanged."""
    if provider != "grok":
        return None
    # Override rather than default, so inherited values cannot re-enable integrations.
    env = dict(os.environ if base_env is None else base_env)
    if os.name == "nt":
        # Windows variable names are case-insensitive, so another spelling of a switch
        # would sit beside the override and could be the one the child resolves.
        for key in [key for key in env if key.upper() in GROK_HEADLESS_ENV]:
            del env[key]
    env.update(GROK_HEADLESS_ENV)
    return env


def executable(provider, override=None):
    if override is not None:
        if not isinstance(override, list) or not override or not all(isinstance(x, str) for x in override):
            raise ValueError("Executable override must be a nonempty argv array")
        resolved = shutil.which(override[0])
        if not resolved:
            raise ValueError(f"Executable not found: {override[0]}")
        if Path(resolved).suffix.lower() in (".cmd", ".bat", ".ps1"):
            raise ValueError("Use a native executable or node plus a JS entrypoint, not a shell script")
        return [resolved, *override[1:]]
    found = shutil.which(provider)
    if not found:
        raise ValueError(f"{provider} is not on PATH; install and authenticate its CLI first")
    path = Path(found)
    if os.name != "nt" or path.suffix.lower() not in (".cmd", ".bat", ".ps1"):
        return [str(path)]
    # Resolve known npm packages rather than sending user content through cmd.exe.
    package = path.parent / "node_modules" / PACKAGES.get(provider, "__unsupported__")
    try:
        metadata = json.loads((package / "package.json").read_text(encoding="utf-8"))
        entry = (package / metadata["bin"][provider]).resolve()
        entry.relative_to(package.resolve())
        if not entry.is_file():
            raise ValueError("Entrypoint missing")
        if entry.suffix.lower() == ".exe":
            return [str(entry)]
        node = shutil.which("node")
        if node and entry.suffix.lower() in (".js", ".mjs", ".cjs"):
            return [node, str(entry)]
    except (OSError, KeyError, TypeError, ValueError):
        pass
    raise ValueError(f"Cannot safely resolve {provider}'s Windows shim; configure a native executable argv")


def command(provider, base, work, schema_text, model=None):
    model_args = ["--model", model] if model else []
    if provider == "codex":
        args = ["exec", "--ephemeral", "--ignore-user-config", "--sandbox", "read-only",
                "--skip-git-repo-check", "--color", "never", "--json",
                "--output-schema", str(work / "schema.json"),
                "--output-last-message", str(work / "answer.json"), *model_args, "-"]
        stdin = work / "prompt.txt"
    elif provider == "claude":
        args = ["-p", "--safe-mode", "--no-session-persistence", "--strict-mcp-config",
                "--tools", "", "--disallowedTools", "mcp__*", "--permission-mode", "dontAsk",
                "--output-format", "json", "--json-schema", schema_text, *model_args]
        stdin = work / "prompt.txt"
    elif provider == "gemini":
        args = ["-p", "Review the evidence on stdin and return only the requested JSON.",
                "--approval-mode", "plan", "--policy", str(work / "deny-tools.toml"),
                "--extensions", "none", "--output-format", "json", *model_args]
        stdin = work / "prompt.txt"
    else:
        args = ["--prompt-file", str(work / "prompt.txt"), "--sandbox", "read-only",
                "--permission-mode", "dontAsk", "--no-subagents", "--disable-web-search",
                *GROK_TOOL_LIMITS, "--json-schema", schema_text, "--max-turns", "2", *model_args]
        stdin = None
    return base + args, stdin


def decode(provider, stdout, work, limit):
    usage = None
    if provider == "codex":
        answer = work / "answer.json"
        if not answer.is_file() or answer.stat().st_size > limit:
            raise ValueError("Missing or oversized final Codex answer")
        value = parse_json(answer.read_text(encoding="utf-8"))
        for line in stdout.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("type") == "turn.completed":
                usage = event.get("usage")
    else:
        envelope = parse_json(stdout)
        if not isinstance(envelope, dict):
            raise ValueError("Expected an object response")
        if envelope.get("is_error") or envelope.get("error"):
            raise ValueError("Provider reported an error in its response")
        usage = envelope.get("usage", envelope.get("stats"))
        if "verdict" in envelope:
            value = envelope
        else:
            value = envelope.get("structured_output", envelope.get("structuredOutput",
                                 envelope.get("response", envelope.get("result", envelope.get("text")))))
            if isinstance(value, str):
                value = parse_json(value)
    return value, usage
