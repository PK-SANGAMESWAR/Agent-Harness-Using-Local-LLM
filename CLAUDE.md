# CLAUDE.md

QA-Swarm: a local LangGraph agent swarm. Give it a URL and it explores the web app, plans and writes Playwright E2E tests, runs them, separates product bugs from test bugs, verifies each bug, and files reports. Ollama models sit behind one gateway, state is in SQLite, long-term memory is InsightMemory, and Hermes Agent is the front door via MCP.

Read `ARCHITECTURE.md` before changing structure. `PLAN.md` holds the phases: work only on the current phase (the first one with unchecked boxes) unless asked.

## Workflow: develop → test → move

Implement every PLAN.md item through the `dev-loop` skill: one function at a time, test-first. Each function goes green and gets committed before the next one starts. The loop runs on its own inside a phase and **stops at the phase exit check** so the user can review. Phase work happens on a `phase-<n>` branch.

## Stack

Python 3.12 · uv · LangGraph · FastAPI · httpx (async) · pydantic v2 · Playwright + Chromium (pytest-playwright) · FastMCP · sqlite3 (WAL) · pytest · ruff · Docker (SUTs)

## Layout

```
gateway/      OpenAI-compatible model gateway (aliases, queue, cache, fallback)
graph/        LangGraph qa_graph, QAState, agent subgraph (harness)
agents/       <name>.yaml specs + prompts/<name>.md
mcp_servers/  runner, appmodel, tracker, sut, qa_swarm (FastMCP)
mcp_client/   registry: third-party MCP pools, allowlists, startup validation
explore/      fingerprint, BFS crawler
testgen/      compiler (trace → test), lint (AST rules), data (factories)
testplan/     validate (6 rules), templates
triage/       classify
oracles/      console, network, a11y, visual, invariants
runner/       sandboxed pytest-playwright runs, trace_parser
memory/       MemoryStore, sqlite_vec_store, insight_store
sut/          shoplite/ (own app + bug toggles), conduit/, docker compose
evals/        run_eval, matcher, metrics
db/           schema.sql
config/       models.yaml, mcp_servers.yaml, invariants.yaml, swarm.yaml
scripts/      init_db.py, load_test.py
tests/        mirrors source tree; unit/ needs nothing, browser/ needs Chromium, live/ needs Ollama
docs/         benchmarks.md, results.md, api-notes.md
data/ generated/   runtime output, gitignored
```

## Commands

`make` isn't available on this Windows machine. `tasks.py` replaces it:

```
uv run tasks.py init          # uv sync + init_db
uv run tasks.py test          # unit tests (LLM mocked, no browser)
uv run tasks.py test-browser  # Playwright tests (Chromium)
uv run tasks.py test-live     # needs gateway + Ollama
uv run tasks.py lint          # ruff check + ruff format --check
uv run tasks.py check         # test + lint: the green bar for dev-loop
uv run tasks.py sut-up --profile none   # start ShopLite (BUG_PROFILE)
uv run tasks.py sut-up --sut conduit --profile none   # start Conduit (:8200); ShopLite is :8100
uv run tasks.py test-sut      # hand-written smoke journeys against the running container
uv run tasks.py sut-coverage  # stop SUTs, combine and report backend coverage
```

## Rules

1. **All LLM calls go through the gateway** (`http://127.0.0.1:8000/v1`), never to Ollama directly.
2. **The browser only reaches the SUT origin.** Origins come from config.
3. **Agents never see eval ground truth.** `eval_bugs` and `BUG_PROFILE` stay out of every agent tool and prompt.
4. **A bug is filed only after a deterministic reproduction** (3 of 3 from a clean `reset()`).
5. **Code decides, LLM proposes.** Plan validity, lint, classification, budgets and routing are enforced in Python.
6. **Every LLM output is schema-validated** (pydantic, `submit_*` tool). One repair turn, then `invalid_output`.
7. **Prompts live in `agents/prompts/*.md`.** Changing a prompt means rerunning the dev eval and recording the delta in `docs/results.md`.
8. **Tools are implemented once** in Python and exposed as both a LangChain tool and a FastMCP tool. They're deterministic, output is capped at 4 KB, and each has unit tests. Each agent gets at most 8 tools.
9. **All state is in SQLite** (`data/qa.db`, `data/checkpoints.db`). A run resumes after a crash.
10. **Memory goes only through `MemoryStore`.** InsightMemory-specific code stays in `memory/insight_store.py`.
11. Async everywhere in gateway, graph and runner. No blocking calls in the event loop.

## Conventions

- Type hints on public functions. Pydantic models go in `*/schemas.py`.
- Unit tests mock the LLM with a scripted fake. Real-model tests are `@pytest.mark.live` and browser tests are `@pytest.mark.browser`.
- Logging is structured JSON with `run_id` (and `node`/`test_id` where known).
- Limits (budgets, max charters, depth, retries) go in `config/*.yaml`, not constants.
- Commits are small, one concern each, formatted `area: change` (e.g. `shoplite: add cart bug toggles`).

## Definition of done

`uv run tasks.py check` is green, docs are updated if behaviour or schema changed, and the PLAN.md box is ticked. For any graph or prompt change, a dev-subset eval row goes in `docs/results.md`.

## Gotchas

- Third-party APIs drift. Use the `api-checker` agent to confirm Playwright MCP flags, the LangGraph and LangChain MCP client, FastMCP and InsightMemory before coding against them. Findings go in `docs/api-notes.md`.
- Ollama model swaps cost seconds. Keep `OLLAMA_MAX_LOADED_MODELS=2` and group dispatch by alias.
- Cache only `temperature=0` requests.
- SQLite: one connection per coroutine, WAL, short transactions.
- Small models over-claim. If precision drops, check critic rejection stats before editing prompts.
- `.gitignore` ignores `lib/` and `var/`, so pick other names for source folders.
