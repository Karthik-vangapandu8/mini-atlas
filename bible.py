import json 
import sqlite3
from pathlib import Path
from schemas import EpisodeExtraction, StrategyPlan, LocalizedMapping

class StoryBible:
    def __init__(self,db_path:Path):
        self.db_path= db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS episodes (
                    episode_no INTEGER PRIMARY KEY,
                    original_text TEXT,
                    summary TEXT,
                    cliffhanger TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS characters (
                    canonical_name TEXT UNIQUE,
                    aliases_json TEXT,
                    role TEXT,
                    family_links_json TEXT,
                    first_seen_ep INTEGER
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS entities (
                    source_term TEXT UNIQUE,
                    category TEXT,
                    context TEXT,
                    first_seen_ep INTEGER
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS strategy_meta (
                    id INTEGER PRIMARY KEY,
                    target_culture TEXT,
                    tone_guide TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS strategy (
                    source_term TEXT UNIQUE,
                    tier TEXT,
                    guideline TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS mappings (
                    source_name TEXT UNIQUE,
                    localized_name TEXT UNIQUE,
                    item_type TEXT,
                    rationale TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS review_queue (
                    source_name TEXT UNIQUE,
                    current_localized TEXT,
                    reason TEXT,
                    status TEXT DEFAULT 'NEEDS_HUMAN_REVIEW'
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS adapted_episodes (
                    episode_no INTEGER PRIMARY KEY,
                    adapted_text TEXT,
                    leaks_json TEXT,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    cost_usd REAL
                )
            """)

    def save_extraction(self, extraction: EpisodeExtraction, original_text: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO episodes VALUES (?, ?, ?, ?)",
                (extraction.episode_no, original_text, extraction.summary, extraction.cliffhanger),
            )
            for ch in extraction.characters:
                conn.execute(
                    "INSERT OR IGNORE INTO characters VALUES (?, ?, ?, ?, ?)",
                    (ch.canonical_name, json.dumps(ch.aliases), ch.role, json.dumps(ch.family_links), extraction.episode_no),
                )
            for ent in extraction.entities:
                conn.execute(
                    "INSERT OR IGNORE INTO entities VALUES (?, ?, ?, ?)",
                    (ent.source_term, ent.category, ent.context, extraction.episode_no),
                )
    def get_known_items(self):
        with sqlite3.connect(self.db_path) as conn:
            chars = conn.execute("SELECT canonical_name, aliases_json FROM characters").fetchall()
            ents = [r[0] for r in conn.execute("SELECT source_term FROM entities").fetchall()]
        return chars, ents
    def get_entities_full(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT source_term, category, context FROM entities"
            ).fetchall()
    def save_strategy(self, plan: StrategyPlan):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO strategy_meta VALUES (1, ?, ?)",
                (plan.target_culture, plan.tone_guide),
            )
            for item in plan.entity_strategies:
                conn.execute(
                    "INSERT OR REPLACE INTO strategy VALUES (?, ?, ?)",
                    (item.source_term, item.tier, item.guideline),
                )

    def get_characters_full(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT canonical_name, aliases_json, role, family_links_json FROM characters"
            ).fetchall()

    def get_strategy_meta(self):
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT target_culture, tone_guide FROM strategy_meta WHERE id = 1"
            ).fetchone()
        return row or ("", "")

    def get_strategy_full(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute("""
                SELECT e.source_term, e.category, e.context, s.tier, s.guideline
                FROM entities e
                LEFT JOIN strategy s ON e.source_term = s.source_term
            """).fetchall()

    def save_mappings(self, mappings: list[LocalizedMapping]):
        # Deterministic 1:1 bidirectional uniqueness check before writing
        seen_src: set[str] = set()
        seen_loc: set[str] = set()
        for m in mappings:
            src_key = m.source_name.strip().lower()
            loc_key = m.localized_name.strip().lower()
            if src_key in seen_src:
                raise ValueError(f"Duplicate source_name in batch: {m.source_name}")
            if loc_key in seen_loc:
                raise ValueError(f"1:1 violation — duplicate localized_name: {m.localized_name}")
            seen_src.add(src_key)
            seen_loc.add(loc_key)

        with sqlite3.connect(self.db_path) as conn:
            for m in mappings:
                conn.execute("DELETE FROM mappings WHERE source_name = ?", (m.source_name,))
                conn.execute(
                    "INSERT INTO mappings (source_name, localized_name, item_type, rationale) VALUES (?, ?, ?, ?)",
                    (m.source_name, m.localized_name, m.item_type, m.rationale),
                )

    def get_all_mappings(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT source_name, localized_name, item_type, rationale FROM mappings"
            ).fetchall()

    def update_single_mapping(self, source_name: str, localized_name: str, item_type: str, rationale: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM mappings WHERE source_name = ?", (source_name,))
            conn.execute(
                "INSERT INTO mappings (source_name, localized_name, item_type, rationale) VALUES (?, ?, ?, ?)",
                (source_name, localized_name, item_type, rationale),
            )

    def clear_review_queue(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM review_queue")

    def flag_for_human(self, source_name: str, current_localized: str, reason: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO review_queue (source_name, current_localized, reason, status) VALUES (?, ?, ?, 'NEEDS_HUMAN_REVIEW')",
                (source_name, current_localized, reason),
            )

    def get_review_queue(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT source_name, current_localized, reason, status FROM review_queue"
            ).fetchall()

    def resolve_human_review(
        self,
        source_name: str,
        approved_localized: str,
        item_type: str = "entity",
        rationale: str = "Human-approved via HITL",
    ):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM mappings WHERE source_name = ?", (source_name,))
            conn.execute(
                "INSERT INTO mappings (source_name, localized_name, item_type, rationale) VALUES (?, ?, ?, ?)",
                (source_name, approved_localized, item_type, rationale),
            )
            conn.execute(
                "UPDATE review_queue SET current_localized = ?, status = 'APPROVED' WHERE source_name = ?",
                (approved_localized, source_name),
            )

    def get_episodes_full(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT episode_no, original_text, summary, cliffhanger FROM episodes ORDER BY episode_no"
            ).fetchall()

    def save_adapted_episode(
        self,
        episode_no: int,
        adapted_text: str,
        leaks: list[str],
        prompt_tokens: int,
        completion_tokens: int,
        cost_usd: float,
    ):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO adapted_episodes VALUES (?, ?, ?, ?, ?, ?)",
                (episode_no, adapted_text, json.dumps(leaks), prompt_tokens, completion_tokens, cost_usd),
            )

    def get_adapted_episodes(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT episode_no, adapted_text, leaks_json, prompt_tokens, completion_tokens, cost_usd FROM adapted_episodes ORDER BY episode_no"
            ).fetchall()
