# Design and trust boundaries

The building agent owns edits. The Python runner owns packet capture, process lifecycle and validation. The advisor returns evidence-backed suggestions. This division allows any shell-capable IDE agent to participate without adding another model just to relay output.

```mermaid
flowchart LR
    B[Builder and selected evidence] --> P[Freeze packet and compute hash]
    P --> A[One advisor]
    A --> V[Validate result]
    V --> F[Builder verifies findings and fixes]
    F --> R[Bounded follow-up with new evidence]
    A -->|Execution failure| X[Next allowed provider]
    X --> V
```

Each call gets a fresh temporary working directory, separate from the source project. The full packet goes through stdin or a prompt file. The runner does not gather Git changes automatically: explicitly include relevant final files, diff files, tests and evidence. A plain `git diff` alone misses staged and untracked work.

The stored packet contains only selected file labels and contents, not absolute source paths. Its SHA-256 includes the brief, profile, paths and content. The original files are checked again when the review ends. This detects changes to selected inputs; it does not detect changes to files that were never selected. Selection across several concurrently changing files is not a transactional repository snapshot. Pause edits during capture for a coherent checkpoint.

## Result handling

Exit status, parseability, schema, artifact hash and verdict consistency are checked separately. The contract requires a summary, findings with evidence and recommendations, and limitations. JSON validity does not prove a finding is true; the builder must reproduce or substantiate it.

Consultation tries each configured provider at most once, within the invocation call and time limits. A completed review ends fallback, including a negative or insufficient-evidence review. Council mode calls every selected member within the same deadline; a finding survives disagreement and a missing member prevents unanimous approval. Council results retain individual opinions, with no extra model synthesis call.

Follow-ups reference a saved result and inherit its round limit. This is cooperative process control, not tamper-proof policy: someone who edits state or starts a new chain can bypass a previous limit. The skill instructs agents to retain the lineage. Per-invocation time and call budgets reset on each allowed round; they are not a shared account-wide quota.

## What is and is not isolated

No shell interpolation is used to launch providers. Stdin reaches EOF, output buffers are bounded, and timeout cleanup attempts to terminate the process tree. POSIX uses a process group; Windows uses `taskkill /T /F`. Windows cleanup is best effort and does not provide Job Object containment; deliberately detached descendants may survive on either platform. Use an external container or VM where hostile-process containment is required.

Provider restrictions differ. Read-only tools, plan modes, safe modes and OS sandboxes are different controls. Providers may write logs or session state in their own profiles, read account configuration, or initialize managed hooks. A separate working directory and a request to avoid tools do not establish a universal security boundary. Review the provider setup before sending confidential material.

Run artifacts contain the actual brief, source snippets and provider replies. Keep `.frontier-advisor/` private. Do not commit logs, credentials or private client content. The tool does not automatically redact secrets; choose evidence deliberately. Models receive source content through their vendor services, even though orchestration is local.

## Deliberate first-release limits

No background watcher, direct API billing, cross-IDE conversation import, automated patch application, parallel councils, visual attachments, or universal model-token cap. A caller can trigger this process at milestones using the skill. Images and browser verification can be added later with explicit evidence contracts. This release reviews UTF-8 text only.
