import asyncio

import pytest

from gateway.config import load_models_config, missing_models
from gateway.ollama_probe import installed_models

pytestmark = pytest.mark.live


def test_every_required_alias_model_is_pulled_and_capable():
    cfg = load_models_config()
    installed = asyncio.run(installed_models(cfg.ollama_url))
    assert missing_models(cfg, installed) == []
