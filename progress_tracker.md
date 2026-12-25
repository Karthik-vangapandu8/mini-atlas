# Mini-Atlas Progress Tracker

**Goal:** Build a 5-phase cultural story adaptation engine (inspired by Pocket FM's **Atlas**) from scratch—adapting a 3-episode *Stranger Things* series from US English into a native **Telugu** audio drama—while learning production Software Python and AI Systems Design step by step.

---

## 1. Pipeline Status

| Phase | Module(s) | Status | Summary |
| --- | --- | --- | --- |
| **Design** | `design.md` | ✅ Done | Written from scratch covering problem, hybrid split, 3-table SQLite Story Bible, Verification Gate (HITL), and eval metrics. |
| **Sample Data** | `data/ep1.txt`–`ep3.txt` | ✅ Done | 3 connected *Stranger Things* episodes with aliases (`El`/`Eleven`, `Chief Hopper`/`Jim Hopper`), family links (`Wheeler`, `Byers`), `$500`, `Eggo waffles`, `Halloween`, `Upside Down`, and cliffhangers. |
| **Phase 1: EXTRACT** | `schemas.py`, `bible.py`, `extract.py` | ✅ Done | Structured extraction via OpenAI (`gpt-4o-mini`) + Pydantic + SQLite persistence + **Progressive Consolidation** (0 duplicate characters!). |
| **Knowledge Graph** | `graph.py` | ✅ Done | Pure-Python BFS connected components over `story_bible.sqlite` detecting family & dependency communities (`['Mike Wheeler', 'Nancy Wheeler']`, `['Joyce Byers', 'Will Byers']`). |
| **Phase 2: STRATEGIZE** | `strategize.py` | ⏳ Next | 3-tier cultural triage (`LOCALIZE`, `ADAPT`, `ORIGINAL`) using Pydantic `Literal` types + `strategy` SQLite table. |
| **Phase 3: LOCALIZE** | `localize.py` | ⬜ Pending | Community-aware character & entity localization into Telugu + **1:1 bidirectional `UNIQUE` validation**. |
| **Phase 4: COMPLETE** | `complete.py` | ⬜ Pending | Deterministic gap & cultural leak checker + targeted self-repair (`max_retries=2`) + Human-in-the-Loop (`NEEDS_HUMAN_REVIEW`). |
| **Phase 5: ADAPT** | `adapt.py` | ⬜ Pending | Jinja2-templated Telugu audio-drama rewriting using the locked Story Bible + Verification Gate. |
| **Evaluation & Benchmark** | `naive_baseline.py`, `eval.py` | ⬜ Pending | Compare Naive Single-Prompt vs. Mini-Atlas on Entity Consistency (deterministic), Nativity & Cultural Relevance (LLM-as-judge), and Cost/Episode. |

---

## 2. Files Built So Far

| File | Responsibility |
| --- | --- |
| `design.md` | Your 1-page architecture spec written in your own words. |
| `schemas.py` | Pydantic data contracts (`Character`, `Entity`, `EpisodeExtraction`). |
| `bible.py` | SQLite Story Bible (`episodes`, `characters`, `entities`) with `UNIQUE` constraints, parameterized SQL, `save_extraction()`, and `get_known_items()`. |
| `extract.py` | Phase 1 OpenAI Structured Outputs extractor with Progressive Consolidation across `ep1.txt`–`ep3.txt`. |
| `graph.py` | Knowledge Graph edge builder + BFS connected-components community detector (`find_communities`). |
| `.env` & `.gitignore` | Stores `OPENAI_API_KEY` safely outside Git (ignores `.env`, `*.sqlite`, `__pycache__/`). |

---

## 3. Real Bugs Caught & Fixed (Your Depth Log!)

1. **Duplicate Characters Across Episodes (`El` vs `Eleven`, `Chief Hopper` vs `Jim Hopper`):**
   * *Why it happened:* Episode 3 ran blind without seeing Episode 2's saved characters, so SQLite's `UNIQUE` treated `"El"` and `"Eleven"` as two separate people.
   * *Fix:* Added `bible.get_known_items()` and passed known characters/entities into `extract_episode(...)` (**Progressive Consolidation**). Result: **6/6 exact characters, 0 duplicates**, and caught `Halloween` + `Eggo waffles`!
2. **Pydantic `ValidationError` on `Entity.episode_no`:**
   * *What it taught:* Pydantic catches schema mismatches immediately at runtime before bad data ever reaches SQLite.
3. **Method typo (`self.__init__db()` vs `self._init_db()`):**
   * *Fix:* Matched method name and verified with a live SQLite deduplication test.

---

## 4. Software Python & AI Concepts Mastered Today

* **`Pydantic BaseModel` & `Field(default_factory=list)`** — typed contracts & safe mutable defaults.
* **`pathlib.Path` & `Path(__file__).parent`** — clean cross-platform file paths.
* **`sqlite3` (`with` context manager, `CREATE TABLE IF NOT EXISTS`, `UNIQUE`, `INSERT OR IGNORE`, `?` parameterized queries)** — safe, persistent local state.
* **`if __name__ == "__main__":`** — making files both independently runnable and safely importable.
* **OpenAI Structured Outputs (`response_format=EpisodeExtraction`)** — guaranteed typed JSON parsing.
* **Graph Connected Components (BFS with `deque` + `visited` set)** — zero-infra Knowledge Graph community detection.

---

## 5. Next Milestone
Add `EntityStrategy` & `StrategyPlan` (`Literal["LOCALIZE", "ADAPT", "ORIGINAL"]`) to `schemas.py` and build **Phase 2 (`strategize.py`)**!
