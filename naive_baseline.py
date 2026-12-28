import json
import time
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from adapt import calc_cost

load_dotenv(Path(__file__).parent / ".env")
client = OpenAI()

NAIVE_PROMPT = """You are a senior Telugu audio-drama writer.
Adapt this English episode into a 1980s Andhra/Telangana Telugu supernatural audio drama
(written in natural English with authentic Telugu cultural names, places, food, INR currency, and [SFX: ...] cues).
Keep all plot beats and the ending cliffhanger."""


def run_naive_baseline(data_dir: Path, out_dir: Path) -> list[dict]:
    """Independent per-episode single-prompt baseline (no Story Bible, no graph, no leak gate)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    usage_rows: list[dict] = []

    for ep_no in (1, 2, 3):
        text = (data_dir / f"ep{ep_no}.txt").read_text(encoding="utf-8")
        t0 = time.perf_counter()
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.4,
            messages=[
                {"role": "system", "content": NAIVE_PROMPT},
                {"role": "user", "content": f"Episode {ep_no}:\n{text}"},
            ],
        )
        elapsed = round(time.perf_counter() - t0, 2)
        adapted = resp.choices[0].message.content or ""
        p_tok = resp.usage.prompt_tokens if resp.usage else 0
        c_tok = resp.usage.completion_tokens if resp.usage else 0
        cost = calc_cost(p_tok, c_tok)

        (out_dir / f"ep{ep_no}_naive.txt").write_text(adapted, encoding="utf-8")
        usage_rows.append(
            {
                "episode_no": ep_no,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "cost_usd": round(cost, 6),
                "latency_sec": elapsed,
            }
        )
        print(f"Naive Ep {ep_no}: tokens={p_tok}+{c_tok} | cost=${cost:.5f} | {elapsed}s")

    (out_dir / "usage.json").write_text(json.dumps(usage_rows, indent=2), encoding="utf-8")
    return usage_rows


if __name__ == "__main__":
    base = Path(__file__).parent
    run_naive_baseline(base / "data", base / "output_naive")
