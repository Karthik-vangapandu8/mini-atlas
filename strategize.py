from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from bible import StoryBible
from schemas import StrategyPlan

load_dotenv(Path(__file__).parent / ".env")
client = OpenAI()

TARGET_CULTURE = "1980s Andhra/Telangana Telugu supernatural audio drama"

SYSTEM_PROMPT = """You are a senior cultural adaptation director for Indian audio dramas.
Given a list of story entities (source_term, category, context) and a target culture:
1. Write a concise tone_guide (2-3 sentences) describing the native voice, pacing, and 1980s Andhra/Telangana atmosphere.
2. For EVERY entity in the list, choose one tier:
   - LOCALIZE: replace completely with a native Telugu cultural equivalent (e.g., local food, festival, INR currency, local town/lab).
   - ADAPT: keep the core concept/mechanic, but adjust the name or framing to feel natural in 1980s Telugu culture.
   - ORIGINAL: keep unchanged if universal.
3. Write a 1-sentence guideline explaining HOW to localize/adapt it (do NOT invent final names yet—just the strategy).
CRITICAL: Return an entry for EVERY input entity using its EXACT source_term string."""


def build_strategy(entities: list, target_culture: str) -> StrategyPlan:
    user_msg = (
        f"Target culture: {target_culture}\n\n"
        f"Entities (source_term, category, context):\n{entities}"
    )
    resp = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        temperature=0.0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        response_format=StrategyPlan,
    )
    return resp.choices[0].message.parsed


if __name__ == "__main__":
    base = Path(__file__).parent
    bible = StoryBible(base / "story_bible.sqlite")

    entities = bible.get_entities_full()
    plan = build_strategy(entities, TARGET_CULTURE)
    bible.save_strategy(plan)

    print(f"Target: {plan.target_culture}")
    print(f"Tone Guide: {plan.tone_guide}\n")
    for item in plan.entity_strategies:
        print(f"  [{item.tier:8}] {item.source_term} -> {item.guideline}")