# Mini-Atlas — 5-Phase Cultural Story Adaptation Engine

A deterministic + LLM story localization pipeline inspired by [Pocket FM's Atlas](https://xtra.pocketfm.com/out-of-pocket/introducing-atlas-powerful-story-adaptation-engine). Mini-Atlas adapts multi-episode English scripts (*Stranger Things*) into a **1980s Andhra/Telangana Telugu supernatural audio drama** while enforcing **0% entity/character drift**, **family surname consistency**, **1:1 bidirectional uniqueness**, and **Human-in-the-Loop (HITL)** verification.

> **Core Engineering Principle:** *The model proposes; deterministic code decides.* LLMs handle extraction, cultural strategy, and creative dialogue—while SQLite constraints, pure-Python BFS community detection, regex zero-leak gates, and structured Pydantic schemas enforce invariants across episodes.

---

## Architecture

```text
  Source Episodes (ep1..ep3 / PDF via ingest_pdf.py)
        │
        ▼
  [Phase 1: EXTRACT]      extract.py + Progressive Consolidation (SQLite)
        │                 Merges aliases (El/011 -> Eleven, Chief Hopper -> Jim Hopper)
        ▼
  [Graph Layer]           graph.py — Pure-Python BFS Connected Components
        │                 Clusters family surnames & dependent places (Wheeler, Byers)
        ▼
  [Phase 2: STRATEGIZE]   strategize.py — 3-Tier Cultural Triage (LOCALIZE / ADAPT / ORIGINAL)
        │                 Persists tone_guide + per-entity guidelines before naming
        ▼
  [Phase 3: LOCALIZE]     localize.py — Characters (with BFS communities) -> Entities
        │                 Deterministic 1:1 bidirectional UNIQUE validation in SQLite
        ▼
  [Phase 4: COMPLETE]     complete.py — Missing-data diff + Cultural Editor Audit
        │                 Targeted regeneration (max_retries=2)
        ├──(unresolved)──▶ SQLite review_queue (NEEDS_HUMAN_REVIEW — HITL)
        ▼
  [Phase 5: ADAPT]        adapt.py + Jinja2 (prompts/adapt_episode.j2)
                          Deterministic regex zero-leak gate + token/cost ledger
```

All 5 phases are persisted to `story_bible.sqlite` (restartable from any phase) and wired into a **LangGraph `StateGraph`** in [`pipeline.py`](./pipeline.py) with conditional HITL routing.

---

## Benchmark: Naive Single-Prompt Baseline vs. Mini-Atlas

Evaluated across 3 connected episodes using **Tier 1 deterministic Python assertions** (regex leak detection + character-matrix drift grading + exact token cost) and a stronger **`gpt-4o`** judge for Cultural Nativity and Plot Fidelity. Full evidence in [`EVALUATION.md`](./EVALUATION.md).

| Metric | Naive Baseline (`gpt-4o-mini`) | Mini-Atlas (5-Phase) | Delta |
| :--- | :---: | :---: | :---: |
| **Deterministic Source Leaks (Ep 1–3)** | `2` (`['Eleven', 'El']`) | **`0`** (`[]`) | **`-2` leaks** |
| **Cross-Episode Name Consistency** | `3/6` (`50%`) | **`5/5` (`100%`)** | **`+50%`** |
| **Cultural Nativity (`gpt-4o`, 1–5)** | `3/5` | **`4/5`** | **`+1`** |
| **Plot Fidelity (`gpt-4o`, 1–5)** | `4/5` | **`5/5`** | **`+1`** |
| **Phase 5 Adaptation Cost (3 Episodes)** | `$0.00111` | `$0.00374` | `+$0.00263` |

### Why Naive Prompting Failed (Verified in `EVALUATION.md`)
- **Character Drift:** Naive renamed `Will Byers` across episodes (`Arjun Naidu` → `Venu` → `Arjun`) and `Jim Hopper` (`Inspector Raju Varma` → `Inspector Raghav`).
- **Name Collisions:** Naive assigned **two different characters** (`Nancy Wheeler` and `Joyce Byers`) the exact same name (`Lakshmi`). Mini-Atlas's 1:1 bidirectional `UNIQUE` check prevents this deterministically.
- **English Leaks:** Naive leaked `'Eleven'` and `'El'` directly into Episode 2.

---

## Real Failure Modes Caught & Fixed During Development

1. **Coreference Duplication (Phase 1):** Initial blind per-episode extraction created duplicate rows (`El` vs `Eleven`, `Chief Hopper` vs `Jim Hopper`). Adding **Progressive Consolidation** (injecting `known_chars`/`known_ents` from SQLite per episode) reduced duplicates to **0** (`6/6` canonical characters).
2. **Cultural Hallucination Caught by Verification Gate (Phase 4):** `gpt-4o-mini` localized `Hawkins National Laboratory` into `"Vijayawada Parantha Kendra"` (*parantha* = flatbread). Phase 4 caught the hallucination, auto-fixed `Eleven -> Padakond` to **`Ekadashi`**, and escalated 2 creative calls (`Vijayawada Prayogashala`, `Pesarattu`) to SQLite `review_queue` (HITL).
3. **Regex False-Positive on Common English Words (Phase 5):** Case-insensitive leak detection caught real Try-1 leaks (`'Eleven'`, `'Wheeler'`) and auto-retried, but falsely flagged the English verb `"Will they uncover..."` against character `Will Byers`. Fixed cleanly via `COMMON_WORD_NAMES` filtering (covered in `pytest`).
4. **Weak-Judge Leniency Bias (Evals):** Grading `gpt-4o-mini` outputs with `gpt-4o-mini` rubber-stamped `10/10` even when Naive drifted names and leaked `'Eleven'`. Upgrading to a **`gpt-4o`** literal character-matrix extractor + deterministic Python drift grader eliminated leniency bias.

---

## Quickstart

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run deterministic unit tests (zero API cost)
pytest -v

# 3. Configure API key and run the full 5-phase LangGraph pipeline
cp .env.example .env   # add your OPENAI_API_KEY
python3 pipeline.py

# Optional: run Naive baseline + calibrated evaluation report
python3 naive_baseline.py && python3 eval.py
```

---

## Project Structure

```text
atlas/
├── schemas.py           # Pydantic v2 contracts for Phases 1–4
├── bible.py             # SQLite Story Bible (episodes, characters, entities, strategy, mappings, review_queue, adapted_episodes)
├── extract.py           # Phase 1: Progressive Consolidation NER + coreference resolution
├── graph.py             # Pure-Python BFS community detection for family/entity clustering
├── strategize.py        # Phase 2: 3-tier cultural transposition plan (LOCALIZE / ADAPT / ORIGINAL)
├── localize.py          # Phase 3: Graph-aware naming + deterministic 1:1 bidirectional validation
├── complete.py          # Phase 4: Missing-data check + cultural verification + targeted retries + HITL queue
├── adapt.py             # Phase 5: Jinja2 script adaptation + regex zero-leak gate + token/cost ledger
├── pipeline.py          # LangGraph StateGraph orchestrating all 5 phases with conditional HITL routing
├── prompts/             # Jinja2 prompt templates (adapt_episode.j2)
├── naive_baseline.py    # Single-prompt baseline for benchmarking
├── eval.py              # Deterministic + gpt-4o calibrated evaluation harness -> EVALUATION.md
├── ingest_pdf.py        # Screenplay PDF chunker (pypdf)
├── tests/test_atlas.py  # Zero-API-cost pytest suite for deterministic invariants
├── output/              # Sample verified 0-leak adapted Telugu audio-drama scripts (ep1–ep3)
├── EVALUATION.md        # Full benchmark metrics & judge evidence
└── design.md            # Original system architecture & design notes
```

---

## Design Tradeoffs & What Changes at 10x Scale

- **Why SQLite + Pure-Python BFS instead of Neo4j?** A single story has `<500` character/entity nodes; SQLite + in-memory BFS executes in `<1ms` with zero Docker/JVM overhead and single-command reproducibility. At 10,000+ interconnected stories or multi-user studio scale, swap `StoryBible` to Postgres + `pgvector` and move BFS to a background worker queue.
- **Why Sequential Phase 1 Extraction?** Running episodes sequentially enables Progressive Consolidation without cross-episode race conditions. For a 100-episode series, Phase 1 would run per-chapter NER in parallel (`asyncio.gather`) followed by a sequential consolidation pass (matching Pocket FM's production architecture).
- **Cost & Latency:** Full Phase 5 adaptation of 3 episodes costs **`$0.00374`** on `gpt-4o-mini` (~`$0.00125/episode`). Caching static system/Story Bible prefixes would cut prompt token costs by ~50% on long 50+ episode runs.
