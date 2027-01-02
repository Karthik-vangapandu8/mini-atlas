import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adapt import build_forbidden_terms, find_source_leaks
from bible import StoryBible
from graph import build_edges_from_db, find_communities
from pipeline import build_atlas_graph
from schemas import Character, Entity, EpisodeExtraction, LocalizedMapping


def _seed_bible(tmp_path: Path) -> StoryBible:
    bible = StoryBible(tmp_path / "test_bible.sqlite")
    ep1 = EpisodeExtraction(
        episode_no=1,
        characters=[
            Character(canonical_name="Mike Wheeler", aliases=["Mike"], role="protagonist", family_links=["Nancy Wheeler"]),
            Character(canonical_name="Nancy Wheeler", aliases=[], role="sister", family_links=["Mike Wheeler"]),
            Character(canonical_name="Will Byers", aliases=["Will"], role="missing boy", family_links=["Joyce Byers"]),
            Character(canonical_name="Joyce Byers", aliases=[], role="mother", family_links=["Will Byers"]),
            Character(canonical_name="Eleven", aliases=["El", "011"], role="mysterious girl", family_links=[]),
        ],
        entities=[
            Entity(source_term="Hawkins National Laboratory", category="location", context="secret lab"),
            Entity(source_term="Wheeler basement", category="location", context="kids hangout"),
            Entity(source_term="Eggo waffles", category="food", context="favorite snack"),
            Entity(source_term="$500", category="currency", context="reward"),
        ],
        summary="Will disappears near Hawkins Lab.",
        cliffhanger="Lights flicker in the Wheeler basement.",
    )
    bible.save_extraction(ep1, "Original episode 1 text.")
    return bible


def test_sqlite_bidirectional_unique_rejects_duplicate_localized_name(tmp_path: Path):
    bible = _seed_bible(tmp_path)
    bad_batch = [
        LocalizedMapping(source_name="Nancy Wheeler", localized_name="Lakshmi", item_type="character", rationale="test"),
        LocalizedMapping(source_name="Joyce Byers", localized_name="Lakshmi", item_type="character", rationale="collision"),
    ]
    with pytest.raises(ValueError, match="1:1 violation"):
        bible.save_mappings(bad_batch)


def test_sqlite_bidirectional_unique_allows_clean_mappings(tmp_path: Path):
    bible = _seed_bible(tmp_path)
    clean_batch = [
        LocalizedMapping(source_name="Mike Wheeler", localized_name="Mohan Venkatesh", item_type="character", rationale="ok"),
        LocalizedMapping(source_name="Nancy Wheeler", localized_name="Nirmala Venkatesh", item_type="character", rationale="ok"),
    ]
    bible.save_mappings(clean_batch)
    rows = bible.get_all_mappings()
    assert len(rows) == 2
    assert {r[1] for r in rows} == {"Mohan Venkatesh", "Nirmala Venkatesh"}


def test_bfs_detects_family_communities_and_entity_dependencies(tmp_path: Path):
    bible = _seed_bible(tmp_path)
    edges = build_edges_from_db(bible.db_path)
    communities = find_communities(edges)
    # Wheeler family + Wheeler basement must cluster together; Byers family must cluster together
    assert ["Mike Wheeler", "Nancy Wheeler", "Wheeler basement"] in communities
    assert ["Joyce Byers", "Will Byers"] in communities


def test_hitl_review_queue_flag_and_approve_flow(tmp_path: Path):
    bible = _seed_bible(tmp_path)
    bible.flag_for_human("Hawkins National Laboratory", "Vijayawada Parantha Kendra", "Parantha is flatbread, not a lab")
    queue = bible.get_review_queue()
    assert len(queue) == 1
    assert queue[0][3] == "NEEDS_HUMAN_REVIEW"

    bible.resolve_human_review("Hawkins National Laboratory", "Vijayawada Prayogashala")
    assert bible.get_review_queue()[0][3] == "APPROVED"
    mappings = {r[0]: r[1] for r in bible.get_all_mappings()}
    assert mappings["Hawkins National Laboratory"] == "Vijayawada Prayogashala"


def test_source_leak_detector_catches_real_leaks(tmp_path: Path):
    bible = _seed_bible(tmp_path)
    forbidden = build_forbidden_terms(bible)
    leaked_text = "El ran past Hawkins toward the Wheeler house with $500 in her pocket."
    leaks = find_source_leaks(leaked_text, forbidden)
    assert "El" in leaks
    assert "Hawkins" in leaks
    assert "Wheeler" in leaks
    assert "$500" in leaks


def test_source_leak_detector_ignores_common_english_verb_will(tmp_path: Path):
    bible = _seed_bible(tmp_path)
    forbidden = build_forbidden_terms(bible)
    clean_text = "Mohan Venkatesh whispered: Will they uncover the secret of Vijayawada Prayogashala?"
    assert find_source_leaks(clean_text, forbidden) == []


def test_langgraph_pipeline_compiles_with_expected_nodes():
    app = build_atlas_graph()
    nodes = set(app.get_graph().nodes.keys())
    for expected in ("extract", "strategize", "localize", "complete", "hitl_pause", "adapt"):
        assert expected in nodes
