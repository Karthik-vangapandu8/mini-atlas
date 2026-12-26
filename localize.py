from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from bible import StoryBible
from graph import build_edges_from_db, find_communities
from schemas import LocalizationBatch, LocalizedMapping

load_dotenv(Path(__file__).parent / ".env")
client = OpenAI()

CHAR_SYSTEM_PROMPT = """You are a Telugu cultural adaptation director for 1980s Andhra/Telangana audio dramas.
Localize EVERY source character into a natural, authentic 1980s Telugu name (written in English transliteration).
STRICT RULES:
1. Family communities MUST share the exact same Telugu surname (e.g., members in the same community group must have matching family names).
2. Every localized_name MUST be 100% unique (never assign the same localized name to two different characters).
3. Keep item_type="character" and preserve the EXACT source canonical_name as source_name.
4. For code-named/mysterious characters like Eleven, adapt to an authentic Telugu equivalent (e.g., "Padakond" or a mysterious numbered/symbolic Telugu nickname that fits 1980s Andhra/Telangana)."""

ENTITY_SYSTEM_PROMPT = """You are a Telugu cultural adaptation director for 1980s Andhra/Telangana audio dramas.
Localize or adapt EVERY source entity following its Phase 2 strategy tier (LOCALIZE / ADAPT / ORIGINAL) and guideline.
STRICT RULES:
1. Follow the already-localized character names if an entity depends on a character or family.
2. Convert US currency to realistic 1980s Indian Rupees (e.g., "five dollars" -> "50 rupees", "$500" -> "5,000 rupees").
3. Every localized_name MUST be 100% unique (no collisions with any other entity or character).
4. Keep item_type="entity" and preserve the EXACT source_term as source_name."""


def localize_characters(
    characters: list,
    communities: list[list[str]],
    target_culture: str,
    tone_guide: str,
) -> list[LocalizedMapping]:
    user_msg = (
        f"Target culture: {target_culture}\n"
        f"Tone guide: {tone_guide}\n\n"
        f"Family/Social Communities (MUST share surname within each group):\n{communities}\n\n"
        f"Characters (canonical_name, aliases, role, family_links):\n{characters}"
    )
    resp = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        temperature=0.0,
        messages=[
            {"role": "system", "content": CHAR_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        response_format=LocalizationBatch,
    )
    return resp.choices[0].message.parsed.mappings


def localize_entities(
    entities_with_strategy: list,
    char_mappings: list[LocalizedMapping],
    target_culture: str,
    tone_guide: str,
) -> list[LocalizedMapping]:
    char_map_str = [(m.source_name, m.localized_name) for m in char_mappings]
    user_msg = (
        f"Target culture: {target_culture}\n"
        f"Tone guide: {tone_guide}\n\n"
        f"Already-localized characters (keep consistent!):\n{char_map_str}\n\n"
        f"Entities with Phase 2 strategy (source_term, category, context, tier, guideline):\n"
        f"{entities_with_strategy}"
    )
    resp = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        temperature=0.0,
        messages=[
            {"role": "system", "content": ENTITY_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        response_format=LocalizationBatch,
    )
    return resp.choices[0].message.parsed.mappings


def run_localize(db_path: Path) -> list[LocalizedMapping]:
    bible = StoryBible(db_path)
    target_culture, tone_guide = bible.get_strategy_meta()
    characters = bible.get_characters_full()
    communities = find_communities(build_edges_from_db(db_path))
    entities_with_strategy = bible.get_strategy_full()

    # Step 1: Localize characters first (with BFS family communities)
    char_mappings = localize_characters(characters, communities, target_culture, tone_guide)

    # Step 2: Localize entities second (with Phase 2 strategy + localized character context)
    ent_mappings = localize_entities(entities_with_strategy, char_mappings, target_culture, tone_guide)

    # Step 3: Deterministic 1:1 bidirectional validation + persist to SQLite
    all_mappings = char_mappings + ent_mappings
    bible.save_mappings(all_mappings)
    return all_mappings


if __name__ == "__main__":
    db = Path(__file__).parent / "story_bible.sqlite"
    mappings = run_localize(db)
    print(f"Saved {len(mappings)} verified 1:1 mappings:\n")
    for m in mappings:
        print(f"  [{m.item_type:9}] {m.source_name:28} -> {m.localized_name}")
