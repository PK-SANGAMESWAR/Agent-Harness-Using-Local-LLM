"""Read-only Ollama inventory: which models are pulled and what they can do."""

from __future__ import annotations

import asyncio

import httpx


async def installed_models(
    ollama_url: str,
    http_timeout: float = 10.0,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, set[str]]:
    """Map each usable model name to its capabilities (completion, tools, embedding, vision).

    Models Ollama lists but can't describe (e.g. `:cloud` stubs answering 410) are left out.
    """
    async with httpx.AsyncClient(
        base_url=ollama_url, timeout=http_timeout, transport=transport
    ) as c:
        tags = (await c.get("/api/tags")).raise_for_status().json()
        names = [m["name"] for m in tags.get("models", [])]

        async def caps(name: str) -> set[str] | None:
            show = await c.post("/api/show", json={"model": name})
            if show.is_error:
                return None
            return set(show.json().get("capabilities", []))

        found = await asyncio.gather(*(caps(n) for n in names))
        return {n: cs for n, cs in zip(names, found, strict=True) if cs is not None}
