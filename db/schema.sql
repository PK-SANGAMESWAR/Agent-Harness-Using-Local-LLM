-- QA-Swarm state (ARCHITECTURE §11). Idempotent: safe to run on an existing db.
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, sut TEXT, sut_version TEXT, mode TEXT,
  status TEXT, started_at TEXT, finished_at TEXT, report_md TEXT);
CREATE TABLE IF NOT EXISTS states(id TEXT PRIMARY KEY, sut TEXT, fingerprint TEXT,
  url_template TEXT, area TEXT, elements_json TEXT, screenshot TEXT, first_run TEXT,
  last_seen_run TEXT);
CREATE TABLE IF NOT EXISTS transitions(id INTEGER PRIMARY KEY, sut TEXT, from_state TEXT,
  to_state TEXT, action TEXT, locator_json TEXT, data_class TEXT, run_id TEXT,
  oracle_hits_json TEXT);
CREATE TABLE IF NOT EXISTS test_plans(run_id TEXT, version INT, plan_json TEXT,
  source TEXT CHECK(source IN ('llm','repair','template')), PRIMARY KEY(run_id, version));
CREATE TABLE IF NOT EXISTS tests(id TEXT PRIMARY KEY, sut TEXT, charter_id TEXT, path TEXT,
  version INT, status TEXT CHECK(status IN ('active','quarantined','retired')),
  created_run TEXT);
CREATE TABLE IF NOT EXISTS test_results(id INTEGER PRIMARY KEY, run_id TEXT, test_id TEXT,
  attempt INT, outcome TEXT, duration_ms INT, error TEXT, trace_path TEXT,
  oracle_hits_json TEXT);
CREATE TABLE IF NOT EXISTS failures(id INTEGER PRIMARY KEY, run_id TEXT, test_id TEXT,
  class TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS heals(id INTEGER PRIMARY KEY, run_id TEXT, test_id TEXT,
  attempt INT, diff TEXT, assertions_before INT, assertions_after INT, ok INT);
CREATE TABLE IF NOT EXISTS bugs(id INTEGER PRIMARY KEY, run_id TEXT, sut TEXT,
  signature TEXT UNIQUE, severity TEXT, title TEXT, report_json TEXT, status TEXT,
  external_id TEXT);
CREATE TABLE IF NOT EXISTS candidates(id INTEGER PRIMARY KEY, run_id TEXT, signature TEXT,
  verdict TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS llm_calls(id INTEGER PRIMARY KEY, run_id TEXT, alias TEXT,
  model TEXT, prompt_tokens INT, completion_tokens INT, latency_ms INT, cache_hit INT,
  fallback INT, ok INT);
CREATE TABLE IF NOT EXISTS tool_calls(id INTEGER PRIMARY KEY, run_id TEXT, node TEXT,
  server TEXT, tool TEXT, ok INT, latency_ms INT, out_bytes INT, truncated INT);
CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY, run_id TEXT, action_json TEXT,
  decision TEXT, decided_at TEXT);
-- Ground truth: never readable by agents (CLAUDE.md rule 3).
CREATE TABLE IF NOT EXISTS eval_bugs(sut TEXT, version TEXT, bug_id TEXT, category TEXT,
  description TEXT, PRIMARY KEY(sut, version, bug_id));
CREATE TABLE IF NOT EXISTS eval_results(run_id TEXT, mode TEXT, bug_id TEXT, found INT,
  matched_bug INT);
