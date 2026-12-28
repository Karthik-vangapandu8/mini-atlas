import argparse
from pathlib import Path
from pypdf import PdfReader


def extract_pdf_chunks(pdf_path: Path, start_page: int, end_page: int, chunks: int, out_dir: Path) -> list[Path]:
    """Extract a page range from a screenplay PDF and split cleanly into N connected episode/act files."""
    reader = PdfReader(str(pdf_path))
    total = len(reader.pages)
    start_idx = max(0, start_page - 1)
    end_idx = min(total, end_page)

    pages_text = []
    for i in range(start_idx, end_idx):
        txt = (reader.pages[i].extract_text() or "").strip()
        if txt:
            pages_text.append(txt)

    out_dir.mkdir(parents=True, exist_ok=True)
    chunk_size = max(1, len(pages_text) // chunks)
    written: list[Path] = []
    for c in range(chunks):
        slice_start = c * chunk_size
        slice_end = len(pages_text) if c == chunks - 1 else (c + 1) * chunk_size
        chunk_text = "\n\n".join(pages_text[slice_start:slice_end])
        out_file = out_dir / f"act{c + 1}.txt"
        out_file.write_text(chunk_text, encoding="utf-8")
        written.append(out_file)
        print(f"Wrote {out_file.name}: {len(chunk_text)} chars ({slice_end - slice_start} pages)")
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a screenplay PDF into connected text chunks for Mini-Atlas.")
    parser.add_argument("pdf", type=Path, help="Path to screenplay PDF")
    parser.add_argument("--start", type=int, default=4, help="1-indexed start page")
    parser.add_argument("--end", type=int, default=15, help="1-indexed end page (inclusive)")
    parser.add_argument("--chunks", type=int, default=3, help="Number of connected chunks")
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "scripts" / "chunks")
    args = parser.parse_args()
    extract_pdf_chunks(args.pdf, args.start, args.end, args.chunks, args.out)
