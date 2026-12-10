import pytest
from pydantic import ValidationError

from gateway.config import ModelsConfig, load_models_config, missing_models


def _cfg(aliases: dict) -> dict:
    return {"ollama_url": "http://127.0.0.1:11434", "aliases": aliases}


def test_repo_config_has_every_architecture_alias():
    cfg = load_models_config()
    assert {"qa/fast", "qa/reason", "qa/code", "qa/embed", "qa/vote"} <= set(cfg.aliases)
    assert "tools" in cfg.aliases["qa/reason"].requires


def test_fallback_must_name_a_known_alias():
    with pytest.raises(ValidationError, match="unknown alias"):
        ModelsConfig.model_validate(_cfg({"qa/a": {"model": "m", "fallback": ["qa/missing"]}}))


def test_fallback_cycle_is_rejected():
    aliases = {
        "qa/a": {"model": "m1", "fallback": ["qa/b"]},
        "qa/b": {"model": "m2", "fallback": ["qa/a"]},
    }
    with pytest.raises(ValidationError, match="cycle"):
        ModelsConfig.model_validate(_cfg(aliases))


def test_vote_members_must_be_real_aliases():
    aliases = {
        "qa/a": {"model": "m1"},
        "qa/vote": {"members": ["qa/a", "qa/vote2"]},
        "qa/vote2": {"members": ["qa/a"]},
    }
    with pytest.raises(ValidationError, match="virtual"):
        ModelsConfig.model_validate(_cfg(aliases))


def test_alias_needs_exactly_one_of_model_or_members():
    with pytest.raises(ValidationError):
        ModelsConfig.model_validate(_cfg({"qa/a": {}}))


def test_missing_models_reports_absent_and_incapable():
    cfg = ModelsConfig.model_validate(
        _cfg(
            {
                "qa/reason": {"model": "r:7b", "requires": ["tools"]},
                "qa/code": {"model": "c:7b"},
                "qa/vision": {"model": "v:4b", "optional": True},
            }
        )
    )
    installed = {"r:7b": {"completion"}}
    assert missing_models(cfg, installed) == [
        "qa/reason: r:7b lacks capability tools",
        "qa/code: c:7b not pulled",
    ]
