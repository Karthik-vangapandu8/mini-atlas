from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from bible import StoryBible
from schemas import EpisodeExtraction

load_dotenv(Path(__file__).parent / ".env")
client = OpenAI()

SYSTEM_PROMPT = """Extract all characters (with aliases & family links), places, food, holidays, money, and special objects,
plus a 2-sentence summary and cliffhanger.
If a character or entity already appears in the known list (even under an alias like El/Eleven or Chief Hopper/Jim Hopper),
REUSE the exact existing canonical_name or source_term—do not create a duplicate."""
def extract_episode(episode_no: int, text: str, known_chars: list, known_ents: list) -> EpisodeExtraction:
    user_msg = (
        f"Known characters (name, aliases): {known_chars}\n"
        f"Known entities: {known_ents}\n\n"
        f"Episode {episode_no}:\n{text}"
    )
    resp = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        temperature=0.0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        response_format=EpisodeExtraction,
    )
    return resp.choices[0].message.parsed

if __name__ == "__main__":
    base = Path(__file__).parent
    bible = StoryBible(base / "story_bible.sqlite")
    for ep_no in (1, 2, 3):
        text = (base / "data" / f"ep{ep_no}.txt").read_text(encoding="utf-8")
        known_chars, known_ents = bible.get_known_items()
        extraction = extract_episode(ep_no, text, known_chars, known_ents)
        bible.save_extraction(extraction, text)
        print(f"Ep {ep_no}: {len(extraction.characters)} chars, {len(extraction.entities)} entities")