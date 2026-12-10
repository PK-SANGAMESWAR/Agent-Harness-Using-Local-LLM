---
name: add-swarm-agent
description: Add or change a QA-Swarm agent (explorer, planner, test_designer, failure_analyst, healer, bug_reporter, critic, reporter): its YAML spec, its prompt and its submit schema. Use when creating an agent, editing an agent prompt, or changing an agent's tools.
---

# add-swarm-agent

An agent is **data, not graph code**: a spec in `agents/<name>.yaml` plus a prompt in `agents/prompts/<name>.md`, run by the harness subgraph `graph/agent.py` (ARCHITECTURE §5.3). Adding an agent should never change `graph/` code. If it seems to, the harness is missing a capability: build that first as its own function.

## Steps

1. **Output schema.** Add a pydantic model to `graph/schemas.py`. It becomes the argument schema of the agent's `submit_<output>` tool. Keep the fields few and flat, because small models fill flat schemas more reliably.
2. **Spec.** Create `agents/<name>.yaml` with `alias` (from ARCHITECTURE §9), `tools` (at most 8, from the allowlist), `submit` (the schema name), and `budget` (steps, tokens, wall_s), using defaults from `config/swarm.yaml`.
3. **Prompt.** Write `agents/prompts/<name>.md`. Describe the role, the input as data (page snapshots and logs are wrapped and labelled as untrusted data), the goal, and how to finish (call `submit_<output>`). Give the target behaviour positively.
4. **Red.** In `tests/graph/agents/test_<name>.py`, drive the harness with the scripted fake LLM (no Ollama). Cover:
   - a valid tool call then a valid submit, giving parsed output
   - an invalid submit, then a repair turn, then success
   - a second invalid submit, giving `invalid_output`
   - a call to a tool outside the allowlist, which is rejected
   - an exceeded budget, giving `partial=True`
5. **Green.** Make the tests pass. Keep code changes inside the spec loader or the schemas.
6. **Eval.** If the prompt or tool set changed, run `uv run evals/run_eval.py --mode swarm --subset dev` and add a row to `docs/results.md` with the delta against the last row.

Done when the five harness tests are green, `uv run tasks.py check` passes, and any eval row needed is recorded.
