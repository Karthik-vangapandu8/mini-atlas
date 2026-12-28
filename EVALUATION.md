# Mini-Atlas Evaluation Report

Benchmark comparing a **Naive Single-Prompt Baseline** (independent per-episode `gpt-4o-mini` translation, no state) against the **Mini-Atlas 5-Phase Pipeline** (`Extract -> Strategize -> Localize -> Complete [HITL] -> Adapt`) across 3 connected *Stranger Things* episodes adapted into a **1980s Andhra/Telangana Telugu supernatural audio drama**.

> **Eval Design:** Tier 1 deterministic Python assertions (regex source-leak detection + cross-episode character-matrix drift grading + exact token cost) paired with a stronger **`gpt-4o`** judge for Cultural Nativity and Plot Fidelity (avoiding weak-judge leniency bias observed when grading `gpt-4o-mini` with `gpt-4o-mini`).

## Side-by-Side Benchmark

| Metric | Naive Baseline | Mini-Atlas (5-Phase) | Delta |
| :--- | :---: | :---: | :---: |
| **Deterministic Source Leaks (Ep 1–3)** | `2` ([[], ['Eleven', 'El'], []]) | **`0`** ([[], [], []]) | **`-2` leaks** |
| **Cross-Episode Name Consistency (Deterministic)** | `3/6` (`50%`) | **`5/5` (`100%`)** | **`+50%`** |
| **Cultural Nativity (`gpt-4o`, 1–5)** | `3/5` | **`4/5`** | `+1` |
| **Plot Fidelity (`gpt-4o`, 1–5)** | `4/5` | **`5/5`** | `+1` |
| **Phase 5 Adaptation Cost (3 Episodes)** | `$0.00111` | `$0.00374` | `$+0.00264` |

## Cross-Episode Character Consistency Matrix

### Naive Single-Prompt Baseline (`3/6` consistent — `50%`)
| Source Character | Ep 1 | Ep 2 | Ep 3 |
| :--- | :--- | :--- | :--- |
| Mike Wheeler | Ravi Reddy | Ravi | Ravi |
| Will Byers | Arjun Naidu | Venu | Arjun |
| Nancy Wheeler | Lakshmi | Lakshmi | Nandini |
| Joyce Byers | — | Lakshmi | Lakshmi |
| Jim Hopper | — | Inspector Raju Varma | Inspector Raghav |
| Eleven | — | Eleven | Chinna |

- **Nativity (3/5):** The adaptation uses Telugu names and settings, such as Ravi Reddy, Arjun Naidu, and Chintalapudi. Cultural elements like Deepavali and local foods like dosas and mirchi bajjis are included. However, there are English leaks like 'Eleven' and 'Kaal Chakra' instead of a Telugu equivalent, and some awkward phrasing like 'video game center' and 'Pac-Man'.
- **Plot Fidelity (4/5):** The main plot points are preserved: the disappearance of a boy, the involvement of a police inspector, and the discovery of a girl with a tattoo. However, there are minor deviations, such as the change from 'Upside Down' to 'Kaal Chakra', and the character dynamics slightly shift with different names and settings.

### Mini-Atlas 5-Phase Pipeline (`5/5` consistent — `100%`)
| Source Character | Ep 1 | Ep 2 | Ep 3 |
| :--- | :--- | :--- | :--- |
| Mike Wheeler | Mohan Venkatesh | Mohan Venkatesh | Mohan Venkatesh |
| Will Byers | Vijay Byreddy | Vijay | Vijay Byreddy |
| Nancy Wheeler | Nirmala Venkatesh | — | Nirmala Venkatesh |
| Joyce Byers | — | Jayashree Byreddy | — |
| Jim Hopper | — | Ravi Kiran | Ravi Kiran |
| Eleven | — | Ekadashi | Ekadashi |

- **Nativity (4/5):** The adaptation effectively localizes the setting to 1980s Andhra/Telangana with Telugu names like Mohan Venkatesh and Vijay Byreddy, and cultural elements such as Bhoota Katha Utsavam and Pesarattu. However, there is a minor inconsistency with the use of 'arcade' and 'walkie-talkie', which slightly detracts from full cultural immersion.
- **Plot Fidelity (5/5):** The adapted episodes maintain the core plot beats and relationships from the original episodes. Mohan's search for Vijay mirrors Mike's search for Will, and the supernatural elements are preserved with the Chakravarthi Lokam paralleling the Upside Down. The cliffhangers and character dynamics are consistent across both versions.

## Real Failure Modes Caught Deterministically During Run
1. **Phase 1 Coreference Drift:** Solved via Progressive Consolidation (`known_chars`/`known_ents` injected per episode) -> `6/6` canonical characters with `0` duplicates (`El`/`011` merged into `Eleven`; `Chief Hopper` merged into `Jim Hopper`).
2. **Phase 3 Family Surnames:** Solved via pure-Python BFS community detection (`graph.py`) -> Wheeler (`Mohan` & `Nirmala Venkatesh`) and Byers (`Vijay` & `Jayashree Byreddy`) share exact surnames.
3. **Phase 4 Cultural Hallucination:** Verification gate caught `Hawkins National Laboratory -> Vijayawada Parantha Kendra` ("Parantha" = flatbread) and auto-fixed `Eleven -> Padakond` to `Ekadashi`, escalating 2 creative decisions (`Vijayawada Prayogashala`, `Pesarattu`) to SQLite `review_queue` (HITL).
4. **Phase 5 Zero-Leak Gate:** Caught live Try-1 leaks (`'Eleven'` in Ep 2, `'Wheeler'` in Ep 3) and auto-retried; fixed regex false-positive on the English verb `"will"` via `COMMON_WORD_NAMES` -> **`0` verified leaks across all 3 episodes**.
5. **Eval Calibration Bug Caught:** Grading `gpt-4o-mini` outputs with `gpt-4o-mini` produced `10/10` leniency bias even when Naive drifted character names and leaked `Eleven`/`El`; upgrading to a **`gpt-4o`** extractor + deterministic Python consistency grader exposed the exact drift cleanly.
