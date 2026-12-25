import json 
import sqlite3
from pathlib import Path
from schemas import EpisodeExtraction , StrategyPlan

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