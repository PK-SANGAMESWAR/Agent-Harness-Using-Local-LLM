"""Tiny HTML helpers for verifying tests (no extra dependency)."""

from html.parser import HTMLParser


class _Form(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.label_for: set[str] = set()
        self.inputs: list[dict] = []
        self._label_depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "label":
            self._label_depth += 1
            if a.get("for"):
                self.label_for.add(a["for"])
        elif tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit"):
            self.inputs.append(a | {"_wrapped": self._label_depth > 0})

    def handle_endtag(self, tag):
        if tag == "label":
            self._label_depth -= 1


def unlabelled_fields(html: str) -> list[str]:
    """Names of form fields with no label (neither wrapping nor label[for=id])."""
    parser = _Form()
    parser.feed(html)
    return [
        i.get("name", "?")
        for i in parser.inputs
        if not i["_wrapped"] and i.get("id") not in parser.label_for and not i.get("aria-label")
    ]
