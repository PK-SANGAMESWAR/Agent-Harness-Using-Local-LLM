---
name: add-bug-toggle
description: Add or change a seeded bug toggle in a system under test (ShopLite b01–b30, Conduit c01–c10), with its ground-truth record and verifying test. Use when seeding a bug or editing BUG_PROFILE behaviour.
---

# add-bug-toggle

A **toggle** is a seeded bug that's off unless its id is in `BUG_PROFILE`. It's ground truth for evals, so agents must never be able to see it (CLAUDE.md rule 3). The shared machinery is in `sut/toggles.py`. Each SUT has its own registry:

| | ShopLite (`bNN`) | Conduit (`cNN`) |
|---|---|---|
| Registry | `sut/shoplite/bugs.py` → `BUGS` | `sut/conduit/qa_hooks/bugs.py` → `BUGS` |
| Profiles | `sut/shoplite/profiles.yaml` | `sut/conduit/qa_hooks/profiles.yaml` |
| Branch on | `active_bugs(request).on("<id>")` | `bug_on("<id>")` |
| HTTP fixture | `make_client(profile, raise_errors=)` | `make_conduit(profile, raise_errors=)` |
| Browser fixture | `shop_server(profile)` + `page` | add a live-server fixture when first needed |
| Tests | `tests/sut/shoplite/bugs/` | `tests/sut/conduit/bugs/` |

## Steps

1. **Register** the bug in the SUT's `BUGS`. Give it an id, a `category` (one of functional, validation, persistence, error_handling, ui_state, race, auth, a11y, visual, performance), a one-sentence `description` of the user-visible symptom, `steps_to_reach` (how many UI steps from login), and `needs_browser` (true when an agent can only observe it in a real browser: JS behaviour, layout, axe).
2. **Red.** Write one check that asserts the *correct* behaviour, parametrized with `both_ways("<id>")`: with profile `none` the check passes, and with profile `<id>` it fails. Use `raise_errors=False` when the symptom is a 500, and `@pytest.mark.browser` for UI bugs. Run it and see the `<id>` case go red, because the toggle doesn't exist yet.
3. **Green.** At the code site, branch on the toggle, keep the correct path as the default, and keep the buggy path minimal and realistic, like a slip a developer could make. Never name the bug in HTML, logs, headers or responses, because the agent would see it. In templates, use a neutral context flag (`email_unlabelled`), never the id.
4. **Profiles.** Add the id to the SUT's profiles. Every bug needs at least one. In ShopLite, `v2` models the next release: some v1 bugs are fixed and new ones appear.
5. **Check.** Run `uv run tasks.py check`, plus `test-browser` if `needs_browser`. Then run `uv run scripts/seed_eval_bugs.py` and confirm each SUT's `eval_bugs` row count equals its total of profile memberships.

Done when the parametrized test is green in both directions (passes with `none`, catches `<id>`), and the ground-truth leak test (`tests/sut/test_ground_truth_leaks.py`) stays green.

## Coverage rules for the set

- ShopLite: at least 5 bugs need 3 or more steps to reach. Conduit: at least 3. Include multi-step state bugs, not only one-request ones.
- Spread the bugs over the categories, and over pages with and without `data-testid`.
