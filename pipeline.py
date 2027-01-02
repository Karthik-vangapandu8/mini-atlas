import argparse
from pathlib import Path
from typing import Literal, TypedDict
from langgraph.graph import END, START, StateGraph
from adapt import run_adapt
from bible import StoryBible
from complete import run_complete
from extract import extract_episode
from localize import run_localize
from strategize import TARGET_CULTURE, build_strategy


class AtlasState(TypedDict):
    db_path: str
    data_dir: str
    out_dir: str
    target_culture: str
    stop_on_hitl: bool
    hitl_pending: int
    adapt_summary: list[dict]


def extract_node(state: AtlasState) -> dict:
    bible = StoryBible(Path(state["db_path"]))
    data_dir = Path(state["data_dir"])
    for ep_no in (1, 2, 3):
        text = (data_dir / f"ep{ep_no}.txt").read_text(encoding="utf-8")
        known_chars, known_ents = bible.get_known_items()
        extraction = extract_episode(ep_no, text, known_chars, known_ents)
        bible.save_extraction(extraction, text)
    return {}


def strategize_node(state: AtlasState) -> dict:
    bible = StoryBible(Path(state["db_path"]))
    entities = bible.get_entities_full()
    plan = build_strategy(entities, state["target_culture"])
    bible.save_strategy(plan)
    return {}


def localize_node(state: AtlasState) -> dict:
    run_localize(Path(state["db_path"]))
    return {}


def complete_node(state: AtlasState) -> dict:
    summary = run_complete(Path(state["db_path"]))
    return {"hitl_pending": summary["escalated_hitl"]}


def route_after_complete(state: AtlasState) -> Literal["hitl_pause", "adapt"]:
    if state["hitl_pending"] > 0 and state["stop_on_hitl"]:
        return "hitl_pause"
    return "adapt"


def hitl_pause_node(state: AtlasState) -> dict:
    bible = StoryBible(Path(state["db_path"]))
    pending = bible.get_review_queue()
    print(f"\n[HITL PAUSE] {len(pending)} item(s) escalated to SQLite review_queue:")
    for src, loc, reason, status in pending:
        print(f"  - [{status}] {src} (current: {loc}) -> {reason}")
    print("Approve items via StoryBible.resolve_human_review(...) then run adapt.py (or --auto-continue).")
    return {}


def adapt_node(state: AtlasState) -> dict:
    results = run_adapt(Path(state["db_path"]), Path(state["out_dir"]))
    return {"adapt_summary": results}


def build_atlas_graph():
    """Compile the 5-phase Mini-Atlas LangGraph StateGraph with conditional HITL routing."""
    graph = StateGraph(AtlasState)
    graph.add_node("extract", extract_node)
    graph.add_node("strategize", strategize_node)
    graph.add_node("localize", localize_node)
    graph.add_node("complete", complete_node)
    graph.add_node("hitl_pause", hitl_pause_node)
    graph.add_node("adapt", adapt_node)

    graph.add_edge(START, "extract")
    graph.add_edge("extract", "strategize")
    graph.add_edge("strategize", "localize")
    graph.add_edge("localize", "complete")
    graph.add_conditional_edges(
        "complete",
        route_after_complete,
        {"hitl_pause": "hitl_pause", "adapt": "adapt"},
    )
    graph.add_edge("hitl_pause", END)
    graph.add_edge("adapt", END)
    return graph.compile()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the 5-phase Mini-Atlas LangGraph pipeline.")
    parser.add_argument("--auto-continue", action="store_true", help="Proceed to Adapt even if HITL items are flagged.")
    args = parser.parse_args()

    base = Path(__file__).parent
    app = build_atlas_graph()
    final_state = app.invoke(
        {
            "db_path": str(base / "story_bible.sqlite"),
            "data_dir": str(base / "data"),
            "out_dir": str(base / "output"),
            "target_culture": TARGET_CULTURE,
            "stop_on_hitl": not args.auto_continue,
            "hitl_pending": 0,
            "adapt_summary": [],
        }
    )
    print("\nPipeline finished. HITL pending:", final_state["hitl_pending"])
