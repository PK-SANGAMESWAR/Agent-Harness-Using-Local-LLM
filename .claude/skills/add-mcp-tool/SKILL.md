---
name: add-mcp-tool
description: Add a tool to one of QA-Swarm's own MCP servers (qa-runner, appmodel, tracker, sut, qa-swarm), implemented once and exposed as both a FastMCP tool and a LangChain tool. Use when creating or changing any agent-callable tool.
---

# add-mcp-tool

A tool is **one pure Python function** with two thin wrappers. The behaviour lives in the function, and the wrappers only adapt it. ARCHITECTURE §3.1 lists which server owns which tool.

## Steps

1. **Check the current API.** If `docs/api-notes.md` doesn't confirm the FastMCP decorator and LangChain tool API, dispatch `api-checker` first.
2. **Schema.** Put the input and output pydantic models in `mcp_servers/<server>/schemas.py`. The output must serialise to at most 4 KB. Use `mcp_servers/common/cap.py:cap_output()`, which truncates the output and sets `truncated: true`.
3. **Red.** In `tests/mcp_servers/<server>/test_<tool>.py`, write tests for the happy path, empty or not-found input, output over 4 KB (it truncates and the flag is set), and determinism (same input gives the same output).
4. **Green.** Write `mcp_servers/<server>/tools.py:<tool>()`. It must be deterministic and side-effect free beyond its stated job, and it reads state through SQLite only.
5. **Expose.** Register the FastMCP wrapper in `mcp_servers/<server>/server.py`, and the LangChain wrapper in `mcp_servers/<server>/lc_tools.py`. Every call is logged to `tool_calls` (node, server, tool, ok, latency, out_bytes, truncated).
6. **Guard.** Check whether the tool could leak eval ground truth (`eval_bugs`, `BUG_PROFILE`, seeding) or reach outside the SUT origin. If it could, it never goes into an agent allowlist. `sut-mcp` seeding is eval-only.
7. **Check.** Run `uv run tasks.py check`. Then add a test that lists the server's tools in-process and asserts the new name is there.

Done when the unit tests pass, the tool appears in the in-process listing, and the 4 KB cap test is green.
