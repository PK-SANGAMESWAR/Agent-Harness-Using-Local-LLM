import asyncio
import json

import httpx

from gateway.ollama_probe import installed_models


def _fake_ollama(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/api/tags":
        return httpx.Response(200, json={"models": [{"name": "qwen2.5:7b"}, {"name": "k:cloud"}]})
    model = json.loads(request.content)["model"]
    if model == "k:cloud":
        return httpx.Response(410)
    return httpx.Response(200, json={"capabilities": ["completion", "tools"]})


def test_maps_models_to_capabilities_and_skips_unavailable():
    got = asyncio.run(
        installed_models("http://ollama", transport=httpx.MockTransport(_fake_ollama))
    )
    assert got == {"qwen2.5:7b": {"completion", "tools"}}
