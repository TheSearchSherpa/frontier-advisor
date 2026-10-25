# Demonstration and website kit

## Public explanation

Frontier Advisor lets a coding or content agent ask another AI model for a focused second opinion through an installed CLI. It packages selected evidence, limits the consultation, checks the response, and returns findings for the building agent to verify. Start with one advisor; use a council when the question warrants it.

It is useful for developers and creators who already work across several AI tools and want a repeatable handoff without manually copying the same context into every interface.

## Five-minute demonstration

1. Explain the problem: a building agent benefits from an independent review, but manual copying and endless councils cost attention and tokens.
2. Show `doctor --provider codex`. Explain that this checks CLI compatibility, not login or model quality.
3. Open `examples/shipping.py` and the brief. The store promises free shipping at $50, but the function checks `> 50`.
4. Run a real consultation and show the JSON result, evidence hash and private run directory. Distinguish this from the explicitly labeled offline simulation.
5. Have the builder verify the $50 boundary, change `>` to `>=`, and test totals below, at and above $50.
6. Re-run with `--follow-up` and the first result path. Show that a third round is blocked under the default two-round limit.
7. Explain the council option and why it is optional. End with the actual repository link and provider prerequisites.

Record the real result, including limitations or failures. Do not script a provider's expected verdict as if it were live model output. Use a fresh copy of the intentionally faulty example for each demonstration.

## Website adaptations

**learnClaudeskills.com:** a beginner walkthrough showing a Claude Code builder consulting Codex, with installation prerequisites, the short session prompt and a real example.

**ClaudeSkillsGitHub.com:** a repository overview explaining the skill versus runner, supported adapters, tests, MIT license and how to contribute a new adapter fixture.

**ClaudeSkillsGuide.com:** a decision guide covering when to use one advisor, when a council helps, how to verify findings, and why missing evidence differs from a failed CLI call.

These are draft angles for publication; no site content is deployed by this repository.

## Claims supported by the implementation

- Runs selected installed CLIs through a shared local interface.
- Defaults to one reviewer, with explicit fallback and council modes.
- Enforces invocation limits, validates structured responses and detects changed selected inputs.
- Keeps the builder responsible for edits and verification.

Avoid claims of universal token savings, guaranteed bug detection, unlimited premium access, complete isolation, or superior reasoning to Claudex Loop until controlled measurements support them.
