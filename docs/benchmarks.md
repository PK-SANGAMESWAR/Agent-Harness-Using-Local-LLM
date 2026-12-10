# Benchmarks

## Hardware and model footprint (2026-12-11)

**Machine:** NVIDIA RTX 4050 Laptop GPU, 6 GB VRAM · 24 GB RAM · Windows 11 · Ollama 0.40.21. Idle GPU use is about 0.95 GB (desktop).

Each model was loaded alone and asked for one short reply. The size and the CPU/GPU split come from `ollama ps`.

| Alias | Model | Context | Loaded size | CPU/GPU split | Decode speed |
|---|---|---|---|---|---|
| `qa/fast` | llama3.2:3b | 32768 (default) | 6.3 GB | 34% / 66% | |
| `qa/fast` | llama3.2:3b | 16384 | 4.0 GB | 100% GPU | 67 tok/s |
| `qa/fast` | llama3.2:3b | 8192 | 3.1 GB | 100% GPU | 63 tok/s |
| `qa/reason` | qwen2.5:7b | 32768 (default) | 6.8 GB | 39% / 61% | |
| `qa/reason` | qwen2.5:7b | 16384 | 5.8 GB | 30% / 70% | 30 tok/s |
| `qa/reason` | qwen2.5:7b | 8192 | 5.4 GB | 24% / 76% | 30 tok/s |
| `qa/code` | qwen2.5-coder:7b | 32768 (default) | 6.8 GB | 39% / 61% | |
| `qa/vision` | gemma3:4b | 32768 (default) | 3.5 GB | 21% / 79% | |
| `qa/embed` | nomic-embed-text | 2048 | 0.34 GB | 100% GPU | |

The decode figures are single short prompts: an indication, not a load test (that comes in Phase 1).

### What this means for the gateway (Phase 1)

- **Set `num_ctx` per alias.** Ollama's default of 32K context pushes every chat model partly onto the CPU. Use 8K for `reason` and `code` (prompts are capped at 4 KB tool outputs), and 8–16K for `fast`.
- **A 7B model never fits fully in 6 GB.** About a quarter of its layers stay on the CPU, even at 8K. Expect about 30 tok/s.
- **Only one 7B model fits at a time.** With `OLLAMA_MAX_LOADED_MODELS=2`, the second model loads mostly on the CPU. Pair a 7B model with `embed` or `fast` only, and dispatch grouped by alias so `reason` and `code` don't thrash.
- **`qa/vote` (reason + code + fast) means model swaps.** Use it only for borderline critic decisions, as ARCHITECTURE §8.3 intends.
