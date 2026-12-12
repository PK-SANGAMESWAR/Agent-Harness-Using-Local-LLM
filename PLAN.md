# PLAN.md — QA-Swarm

**Goal:** a local LangGraph agent swarm that explores a web app, writes and runs Playwright E2E tests, and files verified bugs.

**Success is measured, not demoed.** On seeded-bug apps, `swarm` must beat both the `crawler` baseline and the `single` agent on bug recall, with precision ≥ 0.8. The kept test suite must catch the bugs it found.

Each phase ends with an exit check. Don't start the next phase until it passes.

**Process:** every phase runs through the `dev-loop` skill (develop → test → move, one function at a time). Before work starts, each phase gets a **Breakdown** of functions. The loop stops at the exit check, the `phase-verifier` agent confirms it, and then the user reviews.

---

## Phase 0 — Setup + system under test (SUT) with ground truth (4–5 days, do this first)

- [x] Repo skeleton (see CLAUDE.md), `uv`, Python 3.12, Node 18+, Docker, `tasks.py` (no `make` on Windows)
- [x] `playwright install chromium`, pytest-playwright, pytest-xdist, pytest-json-report
- [x] Ollama + models: fast, reason (**tool-capable**), code, embed; record RAM/VRAM usage
- [x] **ShopLite** (FastAPI + Jinja): auth, catalogue, search, cart, checkout, profile, admin; `data-testid` on key elements in roughly half the pages (so locator quality varies)
- [x] 30 bug toggles via `BUG_PROFILE=b01,b07,...`; `eval_bugs` table filled; v1 and v2 profiles for regression
- [ ] RealWorld Conduit implementation in Docker + 10 seeded bugs
- [x] `sut/` docker compose; backend coverage via coverage.py

**Exit:** `uv run tasks.py sut-up --profile none` passes a hand-written smoke test; each toggle verified by one hand-written test.

### Breakdown

- [x] 0.1 skeleton: pyproject deps and groups, ruff and pytest config (markers `browser`, `live`), `tasks.py`, package dirs; test that `tasks.py` maps each command and that the empty suite runs green
- [x] 0.2 browser tooling: pytest-playwright, xdist, json-report, Chromium installed; browser test that loads a local page and finds an element by role
- [x] 0.3 models: `config/models.yaml` aliases plus a pydantic loader; unit test that the config validates; live test that every model is pulled and `reason` lists the `tools` capability; RAM/VRAM in `docs/benchmarks.md`
- [x] 0.4 db: `db/schema.sql` (ARCHITECTURE §11) plus `scripts/init_db.py`; test that every table exists, WAL is on, and a rerun is idempotent
- [x] 0.5 shoplite core: app factory, its own SQLite store, deterministic seed, `/health`, unlinked `/__sut/reset`, base layout; test that health is OK and reset restores the seed
- [x] 0.6 shoplite auth: register, login, logout, session; test that protected pages redirect when logged out
- [x] 0.7 shoplite catalogue: list with pagination, product detail, search; tests for page sizes, the last page and search hits
- [x] 0.8 shoplite cart: add, update quantity, remove, totals; test that the total equals the sum of the lines
- [x] 0.9 shoplite checkout: address form with validation, place order, confirmation, order history; tests for validation errors and order persistence
- [x] 0.10 shoplite profile: view, edit name and email, change password; tests for persistence and validation
- [x] 0.11 shoplite admin: product CRUD, admin only; tests for access control and CRUD
- [x] 0.12 shoplite testids: `data-testid` on key elements in about half the pages; test that asserts the split
- [x] 0.13 bug registry: `bugs.py` (`BUGS`, `on()`, `BUG_PROFILE` parsing), `profiles.yaml` (none, v1, v2, all), `scripts/seed_eval_bugs.py`; tests for parsing, unknown ids rejected, and seeded row count
- [x] 0.14 toggles b01–b05 (auth)
- [x] 0.15 toggles b06–b11 (catalogue and search)
- [x] 0.16 toggles b12–b17 (cart, including a race)
- [x] 0.17 toggles b18–b23 (checkout, multi-step)
- [x] 0.18 toggles b24–b30 (profile, admin, a11y, visual, performance)
- [x] 0.19 shoplite docker + compose + coverage.py; `tasks.py sut-up`; hand-written browser smoke against the container
- [ ] 0.20 conduit: danjac/realworld (MIT, Django + HTMX), copied in at a pinned commit
  - [x] 0.20a import upstream verbatim + LICENSE, NOTICE, UPSTREAM.md (pinned commit)
  - [x] 0.20b runnable SUT: Django 5.2 LTS pins, env settings (DEBUG off), local htmx/Alpine/CSS, static serving, `/health`, `/__sut/reset`, deterministic seed; upstream's 33 tests still pass
  - [x] 0.20c clean baseline matches the RealWorld spec: escape raw HTML in articles, Your Feed = followed authors, Favorited tab = articles the profile owner favorited
  - [x] 0.20d shared toggle core `sut/toggles.py` (ShopLite refactored onto it), Conduit registry + `bug_on()`, eval_bugs for both SUTs
  - [x] 0.20e toggles c01–c10 (at least 3 multi-step), one verifying test each
  - [ ] 0.20f ground-truth leak test covers every page and served file of both SUTs
  - [ ] 0.20g Conduit Docker + compose + coverage, `sut-up --sut conduit`, hand-written smoke test against the container

## Phase 1 — Model gateway (3 days)

- [ ] `/v1/chat/completions` (tools, `tool_choice`, `response_format`), `/v1/embeddings`, `/v1/models`, `/health`, `/metrics`
- [ ] Aliases, priority queue, semaphores, cache, timeout/retry/fallback, `llm_calls` logging, `qa/vote`
- [ ] Contract test: `ChatOpenAI(base_url=gateway).bind_tools([...])` returns valid tool calls
- [ ] Load test → `docs/benchmarks.md`

**Exit:** tool calling works through the gateway with your chosen reason model.

## Phase 2 — Runner, oracles, own MCP servers (5 days)

- [ ] `runner/`: sandboxed pytest-playwright run, JSON results, trace/screenshot capture, retry policy
- [ ] `runner/trace_parser.py`: trace.zip → actions, failing step, console, network
- [ ] `oracles/`: console, network (4xx/5xx/slow), axe, visual diff with masks, invariants
- [ ] `testgen/lint.py` (AST rules) + `testgen/data.py` (factories + boundary library)
- [ ] FastMCP: `qa-runner-mcp`, `sut-mcp` (no bug-profile tool exposed), `tracker-mcp`, `appmodel-mcp`
- [ ] Check each in MCP Inspector

**Exit:** hand-written tests run via `qa-runner-mcp` from Claude Code; oracles catch b-toggles for 5xx, console, a11y categories with no LLM.

## Phase 3 — Deterministic crawler baseline (3 days)

- [ ] `explore/fingerprint.py` (URL template + element-set hash, Jaccard merge)
- [ ] BFS crawler over links/buttons, auth via storage state, logout as terminal edge
- [ ] App model persisted to `states` / `transitions`
- [ ] `testgen/compiler.py`: path → pytest-playwright skeleton (smoke tests, oracles only)
- [ ] `crawler` mode end-to-end

**Exit:** `crawler` baseline numbers in `docs/results.md` (recall, precision, coverage).

## Phase 4 — Harness + single agent in LangGraph (4 days)

- [ ] `graph/agent.py`: llm ⇄ ToolNode, `budget_guard`, `submit_*` output tools, repair turn
- [ ] `mcp_client/registry.py`: Playwright MCP pool, allowlists, startup validation, output cap
- [ ] `AsyncSqliteSaver` checkpoints; callback handler → `llm_calls`/`tool_calls` with `run_id`
- [ ] `single` mode: one agent explores with Playwright MCP, writes tests, runs them, reports
- [ ] `langgraph dev` works

**Exit:** `single` mode completes on ShopLite; kill mid-run → resume completes.

## Phase 5 — Eval harness (2 days)

- [ ] `evals/run_eval.py --sut shoplite|conduit --profile v1|v2 --mode crawler|single|swarm|swarm+mem --subset dev|full`
- [ ] Matcher: filed bug ↔ seeded bug (signature/area/description; LLM judge + manual spot check)
- [ ] Metrics from ARCHITECTURE §12 → `docs/results.md`
- [ ] `dev` subset: 10 bugs on ShopLite, about 20 minutes per run

**Exit:** `crawler` and `single` rows in the results table.

## Phase 6 — Swarm graph (8–10 days)

- [ ] `QAState` + reducers; nodes from ARCHITECTURE §5.2
- [ ] Parallel explorers via `Send` (area partition, own user, own Playwright MCP process)
- [ ] Planner + `testplan/validate.py` (6 rules) + 3 template plans
- [ ] `dispatch` → `design_test` fan-out; lint gate loop
- [ ] Execute → classify (code) → failure_analyst (ambiguous only)
- [ ] Healer with anti-cheat diff check
- [ ] Bug reporter → minimal repro → critic (3/3 repro, requirements check, dedup, severity)
- [ ] Reporter; quarantine for flaky tests
- [ ] Graph tests with a scripted fake LLM: fan-out, failed lint retry, heal success/reject, flaky quarantine, duplicate bug rejected

**Exit:** `swarm` vs `crawler` vs `single` on ShopLite full + Conduit. If the swarm isn't best, do per-node error analysis from traces before moving on.

## Phase 7 — Memory + regression mode (3–4 days)

- [ ] `MemoryStore`; `SqliteVecStore`, then `InsightMemoryStore` adapter
- [ ] `remember` node: app knowledge, flaky areas, false-positive patterns, signatures
- [ ] Regression mode: load model, re-fingerprint, explore only changed/new states, rerun kept suite first
- [ ] Eval: run v1 → run v2 with and without memory

**Exit:** `swarm+mem` on v2 is faster and at least as accurate as `swarm` on v2.

## Phase 8 — Visual + a11y depth (3 days, optional)

- [ ] Baselines per state; responsive breakpoints (mobile/desktop viewports)
- [ ] `qa/vision` visual_judge for diff triage (if hardware allows)
- [ ] Firefox/WebKit cross-browser run for smoke charters

**Exit:** visual and a11y seeded bugs found with ≤ 1 false positive each.

## Phase 9 — Filing, human in the loop, MCP front door, Hermes (3 days)

- [ ] GitHub MCP → sandbox repo; `interrupt()` approval before external create
- [ ] `qa-swarm-mcp`: `start_run`, `run_status`, `approve_action`, `get_report`, `list_bugs`, `get_suite`
- [ ] Hermes: gateway as provider; register `qa-swarm-mcp`; also Claude Code / Claude Desktop

**Exit:** recorded demo: ask Hermes to test ShopLite, approve 2 bug filings from chat, issues appear in the sandbox repo.

## Phase 10 — Polish (3 days)

- [ ] README: diagram, results table, one-command reproduce
- [ ] Run viewer (static HTML): app-model graph, charters, test results, bugs with trace links
- [ ] Generated suite exported as a standalone repo that runs with plain `pytest`
- [ ] Write-up / LinkedIn post with numbers

---

## Risks

| Risk | Mitigation |
|---|---|
| Too slow on local models | Crawler-first; `dev` subset daily; checkpoint replay after `build_model`; alias-grouped dispatch |
| Small models write brittle tests | Trace-to-test compiler, lint gate, role locators, healer |
| Agents "fix" tests to pass | Anti-cheat diff check; changed expectations → critic |
| False-positive bugs | Code oracles + 3/3 repro + requirements check + dedup |
| Parallel explorers interfere | Separate users, areas and browser processes; `reset()` between phases |
| Playwright MCP / LangChain MCP API changes | Startup validation; all client code in `mcp_client/`; pin versions once stable |
| Seeded bugs too easy | Include race, state and multi-step bugs; at least 5 bugs needing ≥ 3 steps to reach |
| Scope creep | No Phase 8+ work before Phase 6 results exist |

**Estimate:** about 8–9 weeks part-time.
