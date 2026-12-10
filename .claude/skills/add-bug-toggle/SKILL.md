---
name: add-bug-toggle
description: Add or change a seeded bug toggle in a system under test (ShopLite b01–b30, Conduit c01–c10), with its ground-truth record and verifying test. Use when seeding a bug or editing BUG_PROFILE behaviour.
---

# add-bug-toggle

A **toggle** is a seeded bug that's off unless its id is in `BUG_PROFILE`. It's ground truth for evals, so agents must never be able to see it (CLAUDE.md rule 3).

## Steps

1. **Register** the bug in the SUT's registry (`sut/shoplite/bugs.py` → `BUGS`). Give it an id, a `category` (one of functional, validation, persistence, error_handling, ui_state, race, auth, a11y, visual, performance), a one-sentence `description` of the user-visible symptom, `steps_to_reach` (how many UI steps from login), and `needs_browser` (true when an agent can only observe it in a real browser: JS behaviour, layout, axe).
2. **Red.** Write `tests/sut/shoplite/bugs/test_<id>.py` with one check that asserts the *correct* behaviour. Use the `make_client(profile)` fixture for HTTP-level bugs (`raise_errors=False` when the symptom is a 500), or `@pytest.mark.browser` with `shop_server(profile)` + `page` for UI bugs. Parametrize it: with profile `none` the check passes, and with profile `<id>` the check fails. Run it and see the `<id>` case go red, because the toggle doesn't exist yet.
3. **Green.** At the code site, branch on `active_bugs(request).on("<id>")` (from `sut/shoplite/bugs.py`), keep the correct path as the default, and keep the buggy path minimal and realistic, like a slip a developer could make. Never name the bug in HTML, logs, headers or responses, because the agent would see it.
4. **Profiles.** Add the id to `v1` and/or `v2` in `sut/shoplite/profiles.yaml`. Every bug needs at least one. `v2` models the next app release: some v1 bugs are fixed and new ones appear.
5. **Check.** Run `uv run tasks.py check`, plus `test-browser` if `needs_browser`. Then run `uv run scripts/seed_eval_bugs.py` and confirm the `eval_bugs` row count equals the total of profile memberships.

Done when the parametrized test is green in both directions (passes with `none`, catches `<id>`), and `test_no_bug_ids_in_served_files` stays green.

## Coverage rules for the set

- At least 5 bugs need 3 or more steps to reach. Include race and multi-step state bugs, not only one-request ones.
- Spread the bugs over every category, and over pages with and without `data-testid`.
