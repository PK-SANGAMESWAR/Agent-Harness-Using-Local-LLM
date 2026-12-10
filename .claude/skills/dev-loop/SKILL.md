---
name: dev-loop
description: Develop → test → move loop for QA-Swarm. Use when implementing any PLAN.md item or phase, or when the user says "next", "continue the plan" or "start phase N".
---

# dev-loop

One function at a time. Each one goes **red → green → committed** before the next starts. The loop runs on its own inside a phase and stops at the phase exit check.

A **function** is the smallest slice that has observable behaviour and a test that proves it: one module's public function, one endpoint, one bug toggle, one MCP tool. A PLAN.md checkbox usually breaks into several functions.

## 1. Enter the phase

1. Find the current phase: the first one in `PLAN.md` with unchecked boxes. Make sure you're on branch `phase-<n>`, and create it from `main` if it doesn't exist.
2. If the phase has no **Breakdown** list yet, write one under it. List the functions in build order, each as `- [ ] <n>.<k> <function>: <what the test proves>`. Order them so each one stands on finished ones. Commit with `plan: break down phase <n>`.
3. If a function touches a third-party API (Playwright MCP, LangGraph, LangChain MCP, FastMCP, InsightMemory, Ollama), check `docs/api-notes.md`. If it's not covered there, dispatch the `api-checker` agent first.

Done when the breakdown exists and the next unchecked function is chosen.

## 2. Develop (for each function)

1. **Red.** Write the test first, under `tests/` mirroring the source path. Run that one test and watch it fail for the right reason: a missing behaviour, not an import typo.
2. **Green.** Write the least code that passes. Follow CLAUDE.md rules. If the function is a recurring kind, follow its skill: `add-bug-toggle`, `add-mcp-tool` or `add-swarm-agent`.
3. **Check.** Run `uv run tasks.py check` (all unit tests + lint). For browser or live functions, also run `test-browser` or `test-live`. Fix until the whole bar is green, not just the new test.

Done when the new test was seen red, the full bar is green, and the output is in front of you.

## 3. Move

1. Tick the function's box in the Breakdown. When all of a PLAN.md item's functions are ticked, tick that item too.
2. Commit only this function's files, with message `area: change`.
3. Report in one line: `✓ <n>.<k> <function> (<tests passed>)`. Then go back to step 2 with the next function.

When something blocks you (missing model, an API that doesn't match the docs, a design question that only the user can answer), stop and ask. Leave the box unticked and say what's blocking.

## 4. Phase exit

When every Breakdown box is ticked:

1. Dispatch the `rules-reviewer` agent on `git diff main...HEAD`. Fix every finding it confirms, using the develop loop again.
2. Dispatch the `phase-verifier` agent with the phase's **Exit:** line. It runs the check independently and returns PASS or FAIL with evidence.
3. On FAIL: add the missing pieces as new Breakdown functions and loop.
4. On PASS: record any numbers the exit asks for in `docs/`, then **stop**. Report to the user: what was built, the verifier's evidence, open risks, and the suggested merge of `phase-<n>` into `main`. Wait for their go-ahead before starting the next phase.
