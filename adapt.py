import json
import re
from pathlib import Path
from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader
from openai import OpenAI
from bible import StoryBible

load_dotenv(Path(__file__).parent / ".env")
client = OpenAI()

# gpt-4o-mini pricing (USD per 1M tokens)
INPUT_COST_PER_M = 0.15
OUTPUT_COST_PER_M = 0.60
MAX_LEAK_RETRIES = 1


def calc_cost(prompt_tokens: int, completion_tokens: int) -> float:
    return (prompt_tokens / 1_000_000) * INPUT_COST_PER_M + (
        completion_tokens / 1_000_000
    ) * OUTPUT_COST_PER_M


# Common English words that collide with character first names if matched standalone
COMMON_WORD_NAMES = {"will", "may", "mark", "bill", "joy", "hope", "grace"}


def build_forbidden_terms(bible: StoryBible) -> list[str]:
    """Build deterministic list of all source names, aliases, surnames, and entities that must never leak."""
    terms: set[str] = set()
    for canonical, aliases_json, _, _ in bible.get_characters_full():
        terms.add(canonical)
        for part in canonical.split():
            if len(part) >= 4 and part.lower() not in COMMON_WORD_NAMES:
                terms.add(part)
        for alias in json.loads(aliases_json or "[]"):
            if len(alias.strip()) >= 2 and alias.strip().lower() not in COMMON_WORD_NAMES:
                terms.add(alias.strip())
    for source_term, _, _ in bible.get_entities_full():
        terms.add(source_term)
    # Catch standalone US town/currency/brand leaks
    terms.update(["Hawkins", "Eggo", "dollars", "$500"])
    return sorted(terms, key=len, reverse=True)


def find_source_leaks(text: str, forbidden_terms: list[str]) -> list[str]:
    """Deterministic regex check for any leaked English source names/entities."""
    leaks: list[str] = []
    for term in forbidden_terms:
        if term.startswith("$"):
            pattern = re.escape(term)
        else:
            pattern = r"\b" + re.escape(term) + r"\b"
        if re.search(pattern, text, flags=re.IGNORECASE):
            leaks.append(term)
    return leaks


def adapt_episode(
    env: Environment,
    episode_no: int,
    original_text: str,
    target_culture: str,
    tone_guide: str,
    character_mappings: list[tuple[str, str]],
    entity_mappings: list[tuple[str, str]],
    forbidden_terms: list[str],
    prev_summary: str = "",
    prev_cliffhanger: str = "",
) -> tuple[str, list[str], int, int, float]:
    template = env.get_template("adapt_episode.j2")
    total_prompt = 0
    total_completion = 0
    leaked_terms: list[str] = []
    adapted_text = ""

    for attempt in range(MAX_LEAK_RETRIES + 1):
        prompt = template.render(
            episode_no=episode_no,
            original_text=original_text,
            target_culture=target_culture,
            tone_guide=tone_guide,
            character_mappings=character_mappings,
            entity_mappings=entity_mappings,
            prev_summary=prev_summary,
            prev_cliffhanger=prev_cliffhanger,
            leaked_terms=leaked_terms,
        )
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.4,
            messages=[{"role": "user", "content": prompt}],
        )
        adapted_text = resp.choices[0].message.content or ""
        if resp.usage:
            total_prompt += resp.usage.prompt_tokens
            total_completion += resp.usage.completion_tokens

        leaked_terms = find_source_leaks(adapted_text, forbidden_terms)
        if not leaked_terms:
            break
        print(f"  [LEAK DETECTED Ep {episode_no}, try {attempt + 1}]: {leaked_terms} -> retrying...")

    cost = calc_cost(total_prompt, total_completion)
    return adapted_text, leaked_terms, total_prompt, total_completion, cost


def run_adapt(db_path: Path, out_dir: Path) -> list[dict]:
    bible = StoryBible(db_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    env = Environment(loader=FileSystemLoader(db_path.parent / "prompts"))

    target_culture, tone_guide = bible.get_strategy_meta()
    all_mappings = bible.get_all_mappings()
    char_maps = [(r[0], r[1]) for r in all_mappings if r[2] == "character"]
    ent_maps = [(r[0], r[1]) for r in all_mappings if r[2] == "entity"]
    forbidden = build_forbidden_terms(bible)

    episodes = bible.get_episodes_full()
    results: list[dict] = []
    prev_summary = ""
    prev_cliffhanger = ""

    for ep_no, orig_text, summary, cliffhanger in episodes:
        adapted, leaks, p_tok, c_tok, cost = adapt_episode(
            env=env,
            episode_no=ep_no,
            original_text=orig_text,
            target_culture=target_culture,
            tone_guide=tone_guide,
            character_mappings=char_maps,
            entity_mappings=ent_maps,
            forbidden_terms=forbidden,
            prev_summary=prev_summary,
            prev_cliffhanger=prev_cliffhanger,
        )
        bible.save_adapted_episode(ep_no, adapted, leaks, p_tok, c_tok, cost)
        (out_dir / f"ep{ep_no}_adapted.txt").write_text(adapted, encoding="utf-8")

        results.append(
            {
                "episode_no": ep_no,
                "leaks": leaks,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "cost_usd": round(cost, 6),
            }
        )
        print(
            f"Ep {ep_no}: leaks={len(leaks)} {leaks} | tokens={p_tok}+{c_tok} | cost=${cost:.5f}"
        )
        prev_summary = summary
        prev_cliffhanger = cliffhanger

    return results


if __name__ == "__main__":
    base = Path(__file__).parent
    run_adapt(base / "story_bible.sqlite", base / "output")
