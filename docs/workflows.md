# Workflow examples

## Code review

Run meaningful tests first. Write a brief with the intended behavior, changed areas, test results and unanswered question. Select final source and relevant tests. If the reviewer identifies a defect, verify the cited behavior before editing. Run focused verification after the fix and use `--follow-up` for the changed packet.

The builder's normal test and deployment rules still apply. A reviewer cannot convert missing test evidence into a passed test.

## Architecture advice

Use `--profile architecture`. Supply two or three concrete options, constraints, expected load and what is expensive to reverse. One advisor is usually enough. Use a council when distinct expertise or consequential disagreement warrants another call. Supply the same original evidence to both; avoid showing the first answer to the second during independent review.

## Content review

Use `--profile content` and include the draft plus its factual sources as text. Ask for unsupported claims, audience fit and clarity. Source excerpts count toward the evidence budget. This adapter does not browse to verify freshness. The builder must obtain current sources when the subject needs them.

## Skill review

Use `--profile skill`. Include `SKILL.md` and only the scripts or references needed for the scenario. Ask the reviewer to walk through a specific user request and identify ambiguity, unsupported commands, missing failure behavior and unnecessary context. Do not send your entire skill library.

## Cloudflare website checkpoints

Adapt the user's original council workflow with four checkpoints:

1. Brief and design direction: constraints, audience, design rules and alternatives.
2. Layout and components: selected source, SSR/hydration assumptions and test output.
3. Content and schema: final copy, structured data and supporting facts.
4. Release readiness: build/test evidence, routing configuration and unresolved issues.

Choose an advisor per checkpoint by demonstrated performance and availability. Rendered zoom, contrast and responsive behavior need actual browser evidence; source review alone cannot certify them. Keep production deployment under the user's existing authorization rules. Routine implementation decisions should not stall for extra approval just because an advisor is involved.

## Record the disposition

In the builder's task notes, record the run ID, accepted findings and verification, rejected findings with reasons, and remaining uncertainty. Do not treat model consensus as a substitute for evidence. If a second review repeats an unsupported disagreement, stop the chain and report the unresolved point.
