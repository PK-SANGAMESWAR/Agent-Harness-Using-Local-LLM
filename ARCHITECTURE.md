# ARCHITECTURE.md — QA-Swarm

An autonomous web QA agent swarm. Give it a URL. It explores the web app, builds a model of the app, plans tests, writes and runs Playwright end-to-end (E2E) tests, separates product bugs from test bugs, verifies each bug, and files reports. Everything runs locally.

**Stack:** LangGraph (orchestration) · Ollama behind one gateway (models) · Playwright + Chromium (browser) · MCP (tools, own and third-party) · SQLite (state) · InsightMemory (long-term memory) · Hermes Agent (chat front door).

**Outputs per run:** verified bug reports, a regression test suite you can keep, and a coverage report.

---

## 1. System overview

```
Hermes Agent / Claude Code ──MCP──► qa-swarm-mcp (start_run, status, approve, report)
                                          │
                                          ▼
                          LangGraph  qa_graph
  setup → explore ⇉ (N explorers, Send) → build_model → plan → validate
        → dispatch ⇉ design_test (Send) → lint_gate → execute (code)
        → classify → heal ↺ | analyse → critic (reproduce 3x) → file → report → remember
                                          │
              ┌───────────────┬───────────┼──────────────┬──────────────┐
         Playwright MCP   qa-runner-mcp  appmodel-mcp  tracker-mcp    sut-mcp
         (explore, heal)  (pytest run,   (states,      (bugs, dedup)  (reset, seed,
                           traces,        frontier,     GitHub MCP     logs, health)
                           oracles)       coverage)     (gated)
                                          │
  SQLite: qa.db (app model, tests, results, bugs, traces)   checkpoints.db (LangGraph)
  InsightMemory: app knowledge, flaky areas, false-positive patterns, bug signatures
                                          │ all LLM calls
                                          ▼
  Model gateway /v1 → Ollama: fast | reason | code | embed | (vision, optional)
```

**Hard rules**
1. Nothing calls Ollama directly.
2. The browser only reaches the system under test (SUT) origin.
3. Agents never see the eval ground truth (which bugs were seeded).
4. A bug is filed only after a deterministic reproduction.

---

## 2. Model gateway (`gateway/`)

OpenAI-compatible FastAPI service on `127.0.0.1:8000`. It handles chat (including tool calling and JSON-schema output), embeddings, `/v1/models`, `/health` and `/metrics`.

| Alias | Used by | Size guide |
|---|---|---|
| `qa/fast` | reporter, summaries | ~3B |
| `qa/reason` | explorer, planner, failure analyst, critic | 7–8B, **tool-capable** |
| `qa/code` | test designer, healer | 7B coder |
| `qa/embed` | memory, bug deduplication | embedding model |
| `qa/vision` (optional) | visual bug judgement on screenshots | small vision-language model, if hardware allows |
| `qa/vote` | critic ensemble (N models, majority) | virtual |

**Per request:** alias resolution, cache (only at `temperature=0`), priority queue (`interactive > swarm > eval`), a per-alias semaphore, then Ollama. Every call is logged to `llm_calls`. Timeout is 120 s, with 1 retry and a fallback chain.

**Ollama env:** `OLLAMA_MAX_LOADED_MODELS=2`, `OLLAMA_NUM_PARALLEL=2`, `keep_alive=30m`. Dispatch groups tasks by alias so models swap less often.

LangChain side: `ChatOpenAI(base_url="http://127.0.0.1:8000/v1", api_key="local", model="qa/reason")`.

---

## 3. Tools and MCP

Each tool is implemented once in Python. The graph uses it as a LangChain tool, and a FastMCP server exposes the same function to Hermes and Claude.

### 3.1 Own MCP servers

| Server | Tools | Notes |
|---|---|---|
| `qa-runner-mcp` | `run_tests(paths, retries, workers)`, `get_result(run_id)`, `trace_summary(test_id)`, `failure_snapshot(test_id)`, `lint_test(path)` | pytest-playwright in a Docker sandbox; JSON results; traces, screenshots and video kept on failure |
| `appmodel-mcp` | `get_states(filter)`, `get_frontier(area)`, `record_transition(...)`, `get_path(from,to)`, `coverage()` | The app model lives in SQLite |
| `tracker-mcp` | `search_bugs(query)`, `create_bug(report)`, `dedupe(signature)`, `list_bugs(run)` | Local bug tracker. External filing goes through GitHub MCP |
| `sut-mcp` | `health()`, `reset()`, `seed(dataset)`, `server_logs(since)`, `create_user()` | Seeding the bug profile is eval-only and is **never exposed to agents** |
| `qa-swarm-mcp` | `start_run(url, scope?, requirements?)`, `run_status`, `approve_action`, `get_report`, `list_bugs`, `get_suite` | Front door for Hermes, Claude Desktop and Claude Code |

**Oracles** are deterministic checks that run automatically on every test. They live in `oracles/`, are called by the runner, and need no LLM:

| Oracle | Flags |
|---|---|
| Console | uncaught exceptions, `console.error` |
| Network | unexpected 4xx/5xx, failed requests, responses slower than a threshold |
| Accessibility | serious/critical axe-core violations (axe injected into the page, or `axe-playwright-python`) |
| Visual | screenshot diff against a baseline (Pillow/pixelmatch), plus masks for dynamic regions |
| Invariants | app-specific rules in `config/invariants.yaml` (e.g. cart total = sum of lines; an item count shown in a list matches the API) |

### 3.2 Third-party MCP servers

| Server | Role | Restrictions |
|---|---|---|
| **Playwright MCP** (`@playwright/mcp`, Chromium) | Explorer and healer drive the live app through accessibility snapshots | headless, `--isolated`, SUT origin only, `--storage-state` for auth; **one process per explorer** (stateful browser) |
| GitHub MCP | File verified bugs to a sandbox repo | write tools need human approval (`interrupt`) |
| Fetch | Read the app's public docs or README for requirements | allowed domains only |
| Filesystem | Read `requirements.md`, existing tests | read-only roots |

```yaml
# config/mcp_servers.yaml (excerpt)
playwright:
  transport: stdio
  command: npx
  args: ["@playwright/mcp@latest", "--headless", "--isolated", "--browser", "chromium",
         "--allowed-origins", "${SUT_ORIGIN}", "--storage-state", "data/auth/state.json"]
  pool: 3          # one process per explorer
runner:   {transport: stdio, command: uv, args: [run, -m, mcp_servers.runner]}
appmodel: {transport: stdio, command: uv, args: [run, -m, mcp_servers.appmodel]}
tracker:  {transport: stdio, command: uv, args: [run, -m, mcp_servers.tracker]}
sut:      {transport: stdio, command: uv, args: [run, -m, mcp_servers.sut]}
github:   {transport: http, url: "${GITHUB_MCP_URL}", enabled: false}
```

Confirm flag names with `npx @playwright/mcp@latest --help`. Confirm the client API (`langchain.mcp`, including persistent sessions) in LangChain's MCP docs. The registry (`mcp_client/registry.py`) checks every allowlisted tool name at startup, so a rename fails CI.

Each agent gets at most 8 tools, because small models choose tools worse as the list grows.

---

## 4. Exploration: building the app model

### 4.1 State fingerprint (`explore/fingerprint.py`)

A page state is identified by:
- the URL template (numeric and UUID segments become `:id`; query values are dropped), plus
- the sorted set of interactive elements as `(role, normalised accessible name)`, plus headings and landmarks.

The fingerprint is a hash of those. Two states merge if their URL templates match and their element sets have Jaccard similarity of at least 0.9. Dynamic text (dates, counts, user content) is ignored.

### 4.2 App model (graph)

- **Node:** a state, with its fingerprint, URL template, element list, screenshot, area (route prefix) and first-seen run.
- **Edge:** an action, with type (click, fill, select, submit, navigate), locator (`role`+`name`, or `label`, or `test-id`), input data class, and result state. Network calls and console errors seen during the action are attached.

### 4.3 Explore loop

- **Seed.** `setup` checks health, resets and seeds the SUT, runs the auth recipe once, and saves Playwright storage state.
- **Partition.** The frontier is split by area (`/products`, `/cart`, `/account`, ...). Each explorer gets its own area, its own seeded user, and its own Playwright MCP process. `Send` runs them in parallel.
- **Explorer step (LLM).** Input: the current snapshot (interactive elements only, at most 4 KB), the untried actions, the area goal, and data strategies. The explorer picks one action. Forms are filled from the data library: valid, empty, boundary, overlong, unicode/emoji, whitespace, negative, zero, very large. The explorer then calls `record_transition`.
- **Deterministic sweep.** A breadth-first crawler of links and buttons, with no LLM, runs first for cheap coverage. The LLM spends its budget on forms, multi-step flows and semantics.
- **Guards.** SUT origin only. Logout is a terminal edge (re-login is automatic). Destructive actions are allowed only because `reset()` exists. Each explorer has a budget of 60 actions or 10 minutes.
- **Stop.** The budget is spent, or there have been no new states in K=15 actions.
- **Oracles run during exploration too.** A 500 error or console exception seen while exploring becomes a bug candidate directly.

### 4.4 Trace-to-test compiler (`testgen/compiler.py`)

Exploration paths compile **deterministically** into pytest-playwright skeletons. Snapshot refs map to `get_by_role/get_by_label/get_by_test_id` locators. The LLM only adds assertions, data variants and negative cases, which keeps generated code reliable on small models.

---

## 5. LangGraph design (`graph/`)

### 5.1 State

```python
class QAState(TypedDict):
    run_id: str; sut: SUTConfig; mode: Mode
    requirements: list[Requirement]                   # optional user stories / expected behaviour
    insights: list[Insight]
    explore_reports: Annotated[list[ExploreReport], operator.add]
    model_summary: AppModelSummary                    # counts, areas, critical flows (not raw model)
    test_plan: TestPlan | None; plan_errors: list[str]; plan_attempts: int
    charter_status: Annotated[dict[str, Status], merge_dicts]
    tests: Annotated[list[TestFile], operator.add]
    results: Annotated[list[TestResult], operator.add]
    failures: Annotated[list[Failure], operator.add]
    heals: Annotated[list[Heal], operator.add]
    candidates: Annotated[list[BugCandidate], operator.add]
    bugs: Annotated[list[Bug], operator.add]
    pending_approval: ApprovalRequest | None
    report_md: str | None
```

### 5.2 Graph

```
START → setup → route_explore ⇉ explore_area (Send per area) → build_model
build_model → recall_memory → plan → validate_plan
validate_plan ─ok→ dispatch | ─err, tries<2→ repair_plan → validate_plan | ─err→ template_plan → dispatch
dispatch ─ready charters→ ⇉ design_test (Send) → lint_gate ─fail, tries<2→ design_test
                                                           └ ok → (collect)
dispatch ─all designed→ execute → classify
classify ─test_bug & heals<2→ heal → execute (that test only)
         ─flaky→ quarantine
         ─product_bug | oracle_hit→ analyse → critic
critic ─verified→ file_bug ─external→ interrupt(approve) → tracker/GitHub
       ─rejected→ (log + memory: false-positive pattern)
all done → report → remember → END
```

- **Dynamic DAG through `Send`.** `dispatch` releases charters whose dependencies are done (e.g. "create product" before "edit product") and sends one `Send` per ready charter. LangGraph runs the branches in parallel and merges results through the reducers.
- **The executor is code, not an agent.** It runs the whole batch through `qa-runner-mcp` (pytest-xdist workers).
- **Concurrency:** `max_concurrency` matches gateway capacity. Explorers are capped by the Playwright pool size.
- **Persistence:** `AsyncSqliteSaver` writes to `data/checkpoints.db`, with `thread_id = run_id`. You can resume after a crash, and fork from after `build_model` to compare planners on the same app model.
- **Human in the loop:** external filing and any action outside the sandbox call `interrupt()`. The human resumes with `approve_action` → `Command(resume=...)`.
- **Studio:** `langgraph.json` → `langgraph dev`.

### 5.3 Agent subgraph: the harness (`graph/agent.py`)

```
agent_llm ─tool_calls→ ToolNode(allowlist) → budget_guard → agent_llm
          ─submit_<output>(...)→ finalize → END
budget_guard ─exceeded→ finalize(partial=True)
```

The final answer is a `submit_*` tool call whose argument schema is the agent's pydantic output. One repair turn is allowed, then the result is `invalid_output`. Budgets (steps, tokens, wall clock) are enforced in code. Each agent is a YAML spec plus a prompt file, and graph code never changes when you add one.

---

## 6. Test planning

**Planner input:** the app model summary (areas, states, critical flows found), requirements, memory insights, and 2 template plans as few-shot examples.

```python
class Charter(BaseModel):
    id: str
    type: Literal["smoke","functional","negative","boundary","a11y","visual","invariant","regression"]
    objective: str                       # one testable sentence
    flow: list[TransitionRef]            # path through the app model
    oracles: list[OracleName]            # at least 1
    data: list[DataClass] = []
    depends_on: list[str] = []
    priority: int = 1                    # risk-based: 0 = critical flow
class TestPlan(BaseModel):
    rationale: str; charters: list[Charter]
```

**Validation (`testplan/validate.py`, code):**
1. Schema is valid.
2. Every `TransitionRef` resolves in the model, and the flow is a connected path.
3. The graph is acyclic, has at most 25 charters, and depth is at most 4.
4. Every critical flow detected (auth, create, edit, delete, search, checkout/submit) has at least one smoke and one negative charter.
5. Every requirement maps to at least one charter.
6. Each charter has at least 1 oracle.

If validation fails, the planner gets up to 2 repair attempts, then a template plan is used.

---

## 7. Test code contract (`testgen/lint.py`, AST-based, enforced)

- Python pytest-playwright, using the `page` fixture. Tagged `@pytest.mark.charter("<id>")`.
- Locators: only `get_by_role`, `get_by_label`, `get_by_placeholder`, `get_by_text`, `get_by_test_id`. No XPath and no positional CSS.
- No `wait_for_timeout` and no `sleep`. Use web-first `expect(...)` only.
- At least 1 `expect` per test. At most 60 lines. Data comes from factories (`testgen/data.py`). Tests must not depend on order: each one seeds its own data through `sut` fixtures.
- Files go to `generated/tests/<area>/test_<charter>.py`. The result is the kept regression suite.

Run command used by the runner:
`pytest generated/tests -n 3 --browser chromium --tracing retain-on-failure --screenshot only-on-failure --json-report --json-report-file=<out>`

---

## 8. Failure classification, healing, verification

### 8.1 Classify (code first, `triage/classify.py`)

| Signal | Class |
|---|---|
| Passes on retry (1 of 3 or 2 of 3) | `flaky` → quarantine, record the area |
| Locator not found, strict-mode violation, or timeout before the first assertion | `test_bug` → heal |
| A fresh snapshot shows the element exists under a different role or name | `test_bug` → heal |
| Assertion fails 3 out of 3, lint is clean | `product_bug_candidate` |
| Oracle hit (5xx, uncaught exception, critical accessibility issue, invariant broken) | `product_bug_candidate` (strong) |
| SUT health check fails | `env` → stop the batch, `reset()` |

The LLM `failure_analyst` only handles ambiguous cases. It reads the trace summary (actions, error, DOM snapshot at the failure, console, network, server logs).

### 8.2 Heal (`healer`, at most 2 attempts)

The healer replays to the failing step through Playwright MCP, takes a fresh snapshot, and proposes a new locator or wait. **Anti-cheat diff check:** a heal must not reduce the number of assertions or change expected values. If it changes an expected value, it goes to the critic as a possible product bug, never as a "fix".

### 8.3 Critic: verify before filing

1. The bug reporter writes a **minimal repro test** from the trace.
2. The runner runs it 3 times from a clean `reset()`. It must fail all 3 times with the same signature.
3. The critic checks it against requirements and the expected-behaviour list (intended behaviour is not a bug).
4. Deduplication: signature = hash(state fingerprint + failing action + error class + normalised message). Embedding similarity against open bugs is also checked.
5. The critic assigns severity with a rubric (blocker / major / minor / cosmetic), using `qa/vote` for borderline cases.

Rejected candidates are stored as false-positive patterns in memory.

### 8.4 Bug report schema

```python
class Bug(BaseModel):
    title: str; severity: Severity; area: str; url_template: str
    steps: list[str]; expected: str; actual: str
    evidence: list[Evidence]             # screenshot, trace.zip, console, network, server log lines
    repro_test: str                      # path; fails 3/3
    signature: str; charter_id: str; confidence: float
```

---

## 9. Agent catalog (`agents/*.yaml`, `agents/prompts/*.md`)

| Agent | Alias | Tools (at most 8) |
|---|---|---|
| `explorer` | reason | browser_navigate, browser_snapshot, browser_click, browser_type, browser_select_option, browser_navigate_back, record_transition, get_frontier |
| `planner` | reason | coverage, get_states, get_path, memory_search |
| `test_designer` | code | get_path, compile_flow, data_factory, write_test, lint_test |
| `failure_analyst` | reason | trace_summary, failure_snapshot, server_logs, get_states |
| `healer` | code | replay_to_step, browser_snapshot, read_test, edit_test, lint_test, run_tests |
| `bug_reporter` | reason | trace_summary, write_repro, search_bugs |
| `critic` (node) | reason / vote | run_tests, dedupe, search_bugs, requirements_check |
| `visual_judge` (optional) | vision | screenshot pair, diff mask |
| `reporter` (node) | fast | list_bugs, coverage, get_result |

Exact Playwright MCP tool names come from its README and are validated at startup.

---

## 10. Memory (`memory/`)

There is one `MemoryStore` protocol with two implementations: an `InsightMemoryStore` adapter (check its current API in the docs) and a `SqliteVecStore` fallback.

**Written after critic decisions only:**
- App knowledge: auth recipe, critical flows, test-data recipes.
- Flaky areas and their timing fixes.
- False-positive patterns ("toast disappears after 3 s, which is intended").
- Bug signatures.

**Read by:** the planner (priorities), the explorer (skip known areas in regression runs), and the critic (false positives and duplicates).

**Regression mode:** on v2 of an app, the stored app model is loaded and states are re-fingerprinted. Only changed or new states are explored, and the kept suite is re-run first.

---

## 11. Data model (`db/schema.sql`, `qa.db`)

```sql
PRAGMA journal_mode=WAL;
CREATE TABLE runs(id TEXT PRIMARY KEY, sut TEXT, sut_version TEXT, mode TEXT, status TEXT,
  started_at TEXT, finished_at TEXT, report_md TEXT);
CREATE TABLE states(id TEXT PRIMARY KEY, sut TEXT, fingerprint TEXT, url_template TEXT, area TEXT,
  elements_json TEXT, screenshot TEXT, first_run TEXT, last_seen_run TEXT);
CREATE TABLE transitions(id INTEGER PRIMARY KEY, sut TEXT, from_state TEXT, to_state TEXT,
  action TEXT, locator_json TEXT, data_class TEXT, run_id TEXT, oracle_hits_json TEXT);
CREATE TABLE test_plans(run_id TEXT, version INT, plan_json TEXT,
  source TEXT CHECK(source IN ('llm','repair','template')), PRIMARY KEY(run_id,version));
CREATE TABLE tests(id TEXT PRIMARY KEY, sut TEXT, charter_id TEXT, path TEXT, version INT,
  status TEXT CHECK(status IN ('active','quarantined','retired')), created_run TEXT);
CREATE TABLE test_results(id INTEGER PRIMARY KEY, run_id TEXT, test_id TEXT, attempt INT,
  outcome TEXT, duration_ms INT, error TEXT, trace_path TEXT, oracle_hits_json TEXT);
CREATE TABLE failures(id INTEGER PRIMARY KEY, run_id TEXT, test_id TEXT, class TEXT, reason TEXT);
CREATE TABLE heals(id INTEGER PRIMARY KEY, run_id TEXT, test_id TEXT, attempt INT,
  diff TEXT, assertions_before INT, assertions_after INT, ok INT);
CREATE TABLE bugs(id INTEGER PRIMARY KEY, run_id TEXT, sut TEXT, signature TEXT UNIQUE,
  severity TEXT, title TEXT, report_json TEXT, status TEXT, external_id TEXT);
CREATE TABLE candidates(id INTEGER PRIMARY KEY, run_id TEXT, signature TEXT, verdict TEXT, reason TEXT);
CREATE TABLE llm_calls(id INTEGER PRIMARY KEY, run_id TEXT, alias TEXT, model TEXT,
  prompt_tokens INT, completion_tokens INT, latency_ms INT, cache_hit INT, fallback INT, ok INT);
CREATE TABLE tool_calls(id INTEGER PRIMARY KEY, run_id TEXT, node TEXT, server TEXT, tool TEXT,
  ok INT, latency_ms INT, out_bytes INT, truncated INT);
CREATE TABLE approvals(id INTEGER PRIMARY KEY, run_id TEXT, action_json TEXT, decision TEXT, decided_at TEXT);
CREATE TABLE eval_bugs(sut TEXT, version TEXT, bug_id TEXT, category TEXT, description TEXT,
  PRIMARY KEY(sut,version,bug_id));            -- ground truth; never readable by agents
CREATE TABLE eval_results(run_id TEXT, mode TEXT, bug_id TEXT, found INT, matched_bug INT);
```

---

## 12. Systems under test and evaluation

**SUTs** (local Docker only):
- **ShopLite**: your own small FastAPI and server-rendered shop (auth, catalogue, cart, checkout, profile, admin), with about 30 bug toggles driven by `BUG_PROFILE`. You control the ground truth, and you can measure backend coverage with coverage.py.
- **RealWorld "Conduit"**: a public reference app (articles, comments, follow), with bugs you seed into one implementation.
- Optional stretch: OWASP Juice Shop, for security-flavoured oracles.

**Bug categories seeded:** functional (wrong total, pagination off-by-one), validation (accepts bad email), persistence (edit not saved), error handling (500 on unicode), UI state (button stuck disabled), race (double submit duplicates an order), auth (page reachable after logout), accessibility (missing label), visual (overlap at a breakpoint), performance (endpoint slower than 3 s).

**Modes compared:**

| Mode | What it is |
|---|---|
| `crawler` | Deterministic BFS plus oracles, no LLM (baseline) |
| `single` | One agent with all tools |
| `swarm` | Full graph |
| `swarm+mem` | Second run on v2 of the app, with memory |

**Metrics:**

| Metric | Definition |
|---|---|
| Bug recall | Seeded bugs found ÷ seeded |
| Precision | Verified bugs that are real ÷ filed |
| Duplicates | Duplicate bugs filed |
| Coverage | States, transitions, backend line coverage |
| Suite quality | % of tests stable over 5 reruns; mutation-style check (do kept tests fail when the bug toggle is on?) |
| Healing | Heal success rate; heals rejected by the anti-cheat check |
| Cost | Wall time, tokens, LLM calls per verified bug |

---

## 13. Safety

| Risk | Control |
|---|---|
| Testing apps you don't own | Allowed SUT origins from config only; refuses public origins unless explicitly allowlisted. Never point it at production |
| Prompt injection in page content | Snapshots are wrapped as data. Agents can't call tools outside their allowlist, and page text can't change the plan or graph routing |
| Browser escaping scope | `--allowed-origins`, isolated profiles, headless, no file upload outside `data/fixtures` |
| Spammy bug filing | Verification (3 out of 3) plus dedup plus human approval for external trackers |
| Secrets | Test accounts are generated by `sut-mcp`. No real credentials. `.env` only |

---

## 14. Key decisions

| Decision | Why |
|---|---|
| Deterministic crawler first, LLM for forms and flows | Cheap coverage; the LLM spends budget where meaning matters |
| Trace-to-test compiler | Small models add assertions instead of writing whole scripts, so code is more reliable |
| Lint gate (locators, no sleeps, at least 1 `expect`) | Stable, maintainable suite |
| Oracles in code | Many bugs (5xx, exceptions, accessibility) need no LLM judgement |
| Anti-cheat on heals | Stops the classic "agent edits the test until it passes" failure |
| 3-of-3 repro before filing | Precision over recall; no flaky noise in the tracker |
| Own SUT with bug toggles | Real ground truth; credible numbers |
| Executor is code | Agents decide; deterministic code runs and measures |
