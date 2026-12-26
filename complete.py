from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from bible import StoryBible
from schemas import LocalizedMapping, VerificationReport, VerificationVerdict

load_dotenv(Path(__file__).parent / ".env")
client = OpenAI()

MAX_RETRIES = 2

VERIFY_SYSTEM_PROMPT = """You are a strict native Telugu cultural editor auditing localized names for a 1980s Andhra/Telangana supernatural audio drama.
Audit EVERY (source_name -> localized_name) mapping carefully and assign one status:
- LOCALIZED: Accurate meaning, authentic 1980s Andhra/Telangana Telugu (or natural INR currency), zero awkward or hallucinated words.
- ORIGINAL: Intentionally kept in original English and appropriate.
- MIXED: Half-English / half-Telugu leak or untranslated Americanism when it should be localized.
- INACCURATE: Wrong Telugu word, nonsensical hallucination (e.g., food word like 'Parantha' used for a research laboratory, wrong meaning for a game/realm/title), or unnatural Telugu phrasing.

Be STRICT. If a Telugu word is misspelled, means the wrong thing, or sounds awkward to a native Telugu speaker, mark it INACCURATE and explain the exact mistake in `issue`. If clean, set `issue` to ""."""

REGEN_SYSTEM_PROMPT = """You are a senior native Telugu cultural adaptation writer for 1980s Andhra/Telangana audio dramas.
Fix ONE broken localized mapping based on the editor's exact feedback.
STRICT RULES:
1. Return a natural, accurate 1980s Andhra/Telangana Telugu name (in clean English transliteration).
2. NEVER reuse any name already in the `forbidden_names` list (1:1 uniqueness required).
3. Preserve the exact `source_name` and `item_type`."""


def find_missing_items(bible: StoryBible) -> list[tuple[str, str]]:
    """Deterministic check: find any character or entity missing from the mappings table."""
    mapped = {row[0] for row in bible.get_all_mappings()}
    missing: list[tuple[str, str]] = []
    for ch in bible.get_characters_full():
        if ch[0] not in mapped:
            missing.append((ch[0], "character"))
    for ent in bible.get_entities_full():
        if ent[0] not in mapped:
            missing.append((ent[0], "entity"))
    return missing


def verify_mappings(mappings: list[tuple], target_culture: str) -> VerificationReport:
    user_msg = (
        f"Target culture: {target_culture}\n\n"
        f"Mappings to audit (source_name, localized_name, item_type, rationale):\n{mappings}"
    )
    resp = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        temperature=0.0,
        messages=[
            {"role": "system", "content": VERIFY_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        response_format=VerificationReport,
    )
    return resp.choices[0].message.parsed


def verify_single(mapping: LocalizedMapping, target_culture: str) -> VerificationVerdict:
    report = verify_mappings(
        [(mapping.source_name, mapping.localized_name, mapping.item_type, mapping.rationale)],
        target_culture,
    )
    return report.verdicts[0]


def regenerate_mapping(
    source_name: str,
    item_type: str,
    bad_localized: str,
    issue: str,
    forbidden_names: set[str],
    target_culture: str,
) -> LocalizedMapping:
    user_msg = (
        f"Target culture: {target_culture}\n"
        f"source_name: {source_name}\n"
        f"item_type: {item_type}\n"
        f"previous_localized_name: {bad_localized}\n"
        f"editor_issue: {issue}\n"
        f"forbidden_names (do NOT reuse): {sorted(forbidden_names)}"
    )
    resp = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        temperature=0.2,
        messages=[
            {"role": "system", "content": REGEN_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        response_format=LocalizedMapping,
    )
    return resp.choices[0].message.parsed


def run_complete(db_path: Path) -> dict:
    bible = StoryBible(db_path)
    bible.clear_review_queue()
    target_culture, _ = bible.get_strategy_meta()

    # Step 1: Deterministic Missing Data Analysis
    missing = find_missing_items(bible)
    existing_rows = bible.get_all_mappings()
    used_names = {r[1].strip().lower() for r in existing_rows}

    fixed_count = 0
    flagged_count = 0

    for src, item_type in missing:
        print(f"  [MISSING] Regenerating {src} ({item_type})...")
        candidate = regenerate_mapping(
            src, item_type, "", "Missing from mappings table", used_names, target_culture
        )
        bible.update_single_mapping(
            candidate.source_name, candidate.localized_name, item_type, candidate.rationale
        )
        used_names.add(candidate.localized_name.strip().lower())
        fixed_count += 1

    # Step 2: Cultural Verification Audit
    all_rows = bible.get_all_mappings()
    row_by_src = {r[0]: r for r in all_rows}
    report = verify_mappings(all_rows, target_culture)

    # Step 3: Targeted Regeneration (max_retries=2) + HITL Escalation
    for v in report.verdicts:
        if v.status in ("LOCALIZED", "ORIGINAL"):
            print(f"  [OK        ] {v.source_name:28} -> {v.localized_name}")
            continue

        print(f"  [{v.status:10}] {v.source_name:28} -> {v.localized_name} | Issue: {v.issue}")
        item_type = row_by_src.get(v.source_name, (None, None, "entity", ""))[2]
        current_loc = v.localized_name
        current_issue = v.issue
        resolved = False

        for attempt in range(1, MAX_RETRIES + 1):
            forbidden = {r[1] for r in bible.get_all_mappings() if r[0] != v.source_name}
            candidate = regenerate_mapping(
                v.source_name, item_type, current_loc, current_issue, forbidden, target_culture
            )
            if candidate.localized_name.strip().lower() in {n.lower() for n in forbidden}:
                current_issue = f"Collision with existing localized name '{candidate.localized_name}'"
                continue

            recheck = verify_single(candidate, target_culture)
            if recheck.status in ("LOCALIZED", "ORIGINAL"):
                bible.update_single_mapping(
                    v.source_name, candidate.localized_name, item_type, candidate.rationale
                )
                print(f"    -> FIXED (try {attempt}): {v.source_name} -> {candidate.localized_name}")
                fixed_count += 1
                resolved = True
                break
            current_loc = candidate.localized_name
            current_issue = recheck.issue

        if not resolved:
            bible.flag_for_human(v.source_name, current_loc, current_issue)
            print(f"    -> ESCALATED TO HITL: {v.source_name} ({current_issue})")
            flagged_count += 1

    return {
        "missing_found": len(missing),
        "fixed": fixed_count,
        "escalated_hitl": flagged_count,
    }


if __name__ == "__main__":
    db = Path(__file__).parent / "story_bible.sqlite"
    summary = run_complete(db)
    print(f"\nPhase 4 Summary: {summary}")
