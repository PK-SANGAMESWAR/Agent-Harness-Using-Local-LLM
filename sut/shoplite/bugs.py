"""Seeded bug toggles: eval ground truth. Never expose ids or this registry to agents.

Code sites branch on `active_bugs(request).on("bNN")`; the correct path is the default.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Literal

import yaml
from fastapi import Request
from pydantic import BaseModel, ConfigDict

PROFILES_PATH = Path(__file__).resolve().parent / "profiles.yaml"

Category = Literal[
    "functional", "validation", "persistence", "error_handling", "ui_state",
    "race", "auth", "a11y", "visual", "performance",
]  # fmt: skip


class Bug(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    category: Category
    description: str  # user-visible symptom, one sentence
    steps_to_reach: int  # UI steps from a logged-in start
    needs_browser: bool = False


def _bugs(*items: Bug) -> dict[str, Bug]:
    return {b.id: b for b in items}


# Filled one toggle at a time (add-bug-toggle skill).
BUGS: dict[str, Bug] = _bugs(
    # auth area
    Bug(id="b01", category="auth", steps_to_reach=2,
        description="After logging out, account pages such as order history are still reachable."),
    Bug(id="b02", category="validation", steps_to_reach=1,
        description="Registration accepts an email address with no domain suffix (dan@shoplite)."),
    Bug(id="b03", category="error_handling", steps_to_reach=1,
        description="Logging in with a non-ASCII character in the email returns a server error."),
    Bug(id="b04", category="functional", steps_to_reach=2,
        description="Logging in from a protected page lands on the home page, not the page asked for."),
    Bug(id="b05", category="validation", steps_to_reach=1,
        description="Registration accepts a 7-character password despite the 8-character rule."),
    # catalogue and search
    Bug(id="b06", category="functional", steps_to_reach=2,
        description="Catalogue page 2 onward starts with the last product of the previous page, so it is listed twice."),
    Bug(id="b07", category="functional", steps_to_reach=1,
        description="Search is case-sensitive: 'LAMP' finds nothing although 'Desk Lamp' exists."),
    Bug(id="b08", category="error_handling", steps_to_reach=1,
        description="Searching for text containing an apostrophe returns a server error."),
    Bug(id="b09", category="performance", steps_to_reach=1,
        description="Search results take more than 3 seconds to load."),
    Bug(id="b10", category="a11y", steps_to_reach=1, needs_browser=True,
        description="The quantity field on the product page has no accessible label."),
    Bug(id="b11", category="ui_state", steps_to_reach=2, needs_browser=True,
        description="Changing the quantity on a product page disables 'Add to cart' for valid quantities."),
    # cart
    Bug(id="b12", category="functional", steps_to_reach=3,
        description="Cart total adds unit prices and ignores line quantities."),
    Bug(id="b13", category="persistence", steps_to_reach=3,
        description="Updating a cart quantity to 10 or more is silently not saved."),
    Bug(id="b14", category="validation", steps_to_reach=3,
        description="Updating a cart quantity accepts more than the available stock."),
    Bug(id="b15", category="persistence", steps_to_reach=3,
        description="Removing one product from the cart empties the whole cart."),
    Bug(id="b16", category="error_handling", steps_to_reach=3,
        description="Updating a cart quantity to a very large number returns a server error."),
    Bug(id="b17", category="ui_state", steps_to_reach=3,
        description="The cart count in the header does not go down after removing a product."),
    # checkout
    Bug(id="b18", category="validation", steps_to_reach=4,
        description="Checkout accepts a one-character postcode."),
    Bug(id="b19", category="race", steps_to_reach=4,
        description="Submitting 'Place order' twice quickly creates two orders for one cart."),
    Bug(id="b20", category="persistence", steps_to_reach=5,
        description="Placing an order does not reduce the product's stock."),
    Bug(id="b21", category="error_handling", steps_to_reach=4,
        description="Placing an order with an emoji in the full name returns a server error."),
    Bug(id="b22", category="auth", steps_to_reach=2,
        description="Order history lists orders placed by other customers."),
    Bug(id="b23", category="functional", steps_to_reach=5,
        description="After a checkout validation error, the address fields are emptied."),
    # profile, admin, a11y, visual, performance
    Bug(id="b24", category="persistence", steps_to_reach=2,
        description="Changing your name on the profile page reports success but the name is not saved."),
    Bug(id="b25", category="auth", steps_to_reach=2,
        description="Changing the password works without the correct current password."),
    Bug(id="b26", category="auth", steps_to_reach=1,
        description="Customers see the Admin link and can open the product admin pages."),
    Bug(id="b27", category="validation", steps_to_reach=3,
        description="The admin product form accepts a negative stock level."),
    Bug(id="b28", category="a11y", steps_to_reach=1, needs_browser=True,
        description="The email field on the registration form has no accessible label."),
    Bug(id="b29", category="visual", steps_to_reach=1, needs_browser=True,
        description="On a phone-width screen the site header covers the page heading."),
    Bug(id="b30", category="performance", steps_to_reach=1,
        description="Product detail pages take more than 3 seconds to load."),
)  # fmt: skip


def load_profiles(path: Path = PROFILES_PATH) -> dict[str, list[str]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {name: list(ids or []) for name, ids in data.items()}


def parse_profile(
    raw: str,
    registry: Mapping[str, Bug] | None = None,
    profiles: Mapping[str, Iterable[str]] | None = None,
) -> frozenset[str]:
    """`none` | `all` | a named profile (v1, v2) | comma-separated ids. Unknown ids raise."""
    registry = BUGS if registry is None else registry
    profiles = load_profiles() if profiles is None else profiles
    text = raw.strip().lower()
    if text in ("", "none"):
        return frozenset()
    if text == "all":
        return frozenset(registry)
    ids = profiles[text] if text in profiles else [p.strip() for p in text.split(",")]
    unknown = sorted(set(ids) - set(registry))
    if unknown:
        raise ValueError(f"unknown bug ids in BUG_PROFILE: {', '.join(unknown)}")
    return frozenset(ids)


class ActiveBugs:
    def __init__(self, active: frozenset[str], registry: Mapping[str, Bug] | None = None):
        self._active = active
        self._registry = BUGS if registry is None else registry

    def on(self, bug_id: str) -> bool:
        if bug_id not in self._registry:
            raise KeyError(f"unregistered bug id {bug_id!r}")
        return bug_id in self._active


def active_bugs(request: Request) -> ActiveBugs:
    return request.app.state.bugs
