"""Model alias config (config/models.yaml): load, validate, and check against installed models."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, Field, model_validator

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "models.yaml"

Capability = Literal["completion", "tools", "embedding", "vision"]


class Alias(BaseModel):
    """A real alias names one Ollama model; a virtual alias (qa/vote) names member aliases."""

    model: str | None = None
    members: list[str] = Field(default_factory=list)
    requires: list[Capability] = Field(default_factory=list)
    fallback: list[str] = Field(default_factory=list)
    optional: bool = False

    @property
    def virtual(self) -> bool:
        return self.model is None

    @model_validator(mode="after")
    def _one_kind(self) -> Self:
        if (self.model is None) == (not self.members):
            raise ValueError("alias needs exactly one of `model` or `members`")
        return self


class ModelsConfig(BaseModel):
    ollama_url: str
    keep_alive: str = "30m"
    aliases: dict[str, Alias]

    @model_validator(mode="after")
    def _references(self) -> Self:
        for name, alias in self.aliases.items():
            for ref in alias.fallback + alias.members:
                if ref not in self.aliases:
                    raise ValueError(f"{name}: unknown alias {ref!r}")
            for member in alias.members:
                if self.aliases[member].virtual:
                    raise ValueError(f"{name}: member {member!r} is virtual")
        for name in self.aliases:
            self._walk_fallbacks(name, [])
        return self

    def _walk_fallbacks(self, name: str, path: list[str]) -> None:
        if name in path:
            raise ValueError(f"fallback cycle: {' -> '.join([*path, name])}")
        for nxt in self.aliases[name].fallback:
            self._walk_fallbacks(nxt, [*path, name])


def load_models_config(path: Path = DEFAULT_PATH) -> ModelsConfig:
    return ModelsConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def missing_models(cfg: ModelsConfig, installed: dict[str, set[str]]) -> list[str]:
    """Problems with required aliases, given installed model name -> capabilities."""
    problems: list[str] = []
    for name, alias in cfg.aliases.items():
        if alias.virtual or alias.optional:
            continue
        caps = installed.get(alias.model) or installed.get(f"{alias.model}:latest")
        if caps is None:
            problems.append(f"{name}: {alias.model} not pulled")
            continue
        problems += [
            f"{name}: {alias.model} lacks capability {c}" for c in alias.requires if c not in caps
        ]
    return problems
