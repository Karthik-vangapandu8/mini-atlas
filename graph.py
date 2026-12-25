from collections import defaultdict, deque
import json
import sqlite3
from pathlib import Path

def find_communities(edges: list[tuple[str, str]]) -> list[list[str]]:
    adj: dict[str, set[str]] = defaultdict(set)
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)

    visited: set[str] = set()
    communities: list[list[str]] = []

    for node in adj:
        if node in visited:
            continue
        group = []
        queue = deque([node])
        visited.add(node)
        while queue:
            curr = queue.popleft()
            group.append(curr)
            for neighbor in adj[curr]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        communities.append(sorted(group))
    return communities


def build_edges_from_db(db_path: Path) -> list[tuple[str, str]]:
    edges: list[tuple[str, str]] = []
    with sqlite3.connect(db_path) as conn:
        chars = conn.execute("SELECT canonical_name, family_links_json FROM characters").fetchall()
        ents = [r[0] for r in conn.execute("SELECT source_term FROM entities").fetchall()]

    # 1. Family links from characters table
    surnames: dict[str, list[str]] = defaultdict(list)
    for name, links_json in chars:
        for link in json.loads(links_json or "[]"):
            edges.append((name, link))
        parts = name.split()
        if len(parts) >= 2:
            surnames[parts[-1]].append(name)

    # 2. Shared surname links (e.g., Mike Wheeler <-> Nancy Wheeler)
    for surname, members in surnames.items():
        for i in range(1, len(members)):
            edges.append((members[0], members[i]))
        # 3. Entity dependency links (e.g., "Wheeler basement" -> Mike Wheeler)
        for ent in ents:
            if surname.lower() in ent.lower():
                edges.append((members[0], ent))

    # 4. Shared place/entity name dependencies (e.g., "Hawkins" <-> "Hawkins National Laboratory")
    for e1 in ents:
        for e2 in ents:
            if e1 != e2 and e1.lower() in e2.lower():
                edges.append((e1, e2))

    return edges


if __name__ == "__main__":
    db = Path(__file__).parent / "story_bible.sqlite"
    edges = build_edges_from_db(db)
    print("Edges:", edges)
    print("\nDetected Communities (keep names consistent within each group!):")
    for idx, group in enumerate(find_communities(edges), 1):
        print(f"  Community {idx}: {group}")



def build_edges_from_db(db_path: Path) -> list[tuple[str, str]]:
    edges: list[tuple[str, str]] = []
    with sqlite3.connect(db_path) as conn:
        chars = conn.execute("SELECT canonical_name, family_links_json FROM characters").fetchall()
        ents = [r[0] for r in conn.execute("SELECT source_term FROM entities").fetchall()]

    # 1. Family links from characters table
    surnames: dict[str, list[str]] = defaultdict(list)
    for name, links_json in chars:
        for link in json.loads(links_json or "[]"):
            edges.append((name, link))
        parts = name.split()
        if len(parts) >= 2:
            surnames[parts[-1]].append(name)

    # 2. Shared surname links (e.g., Mike Wheeler <-> Nancy Wheeler)
    for surname, members in surnames.items():
        for i in range(1, len(members)):
            edges.append((members[0], members[i]))
        # 3. Entity dependency links (e.g., "Wheeler basement" -> Mike Wheeler)
        for ent in ents:
            if surname.lower() in ent.lower():
                edges.append((members[0], ent))

    # 4. Shared place/entity name dependencies (e.g., "Hawkins" <-> "Hawkins National Laboratory")
    for e1 in ents:
        for e2 in ents:
            if e1 != e2 and e1.lower() in e2.lower():
                edges.append((e1, e2))

    return edges


if __name__ == "__main__":
    db = Path(__file__).parent / "story_bible.sqlite"
    edges = build_edges_from_db(db)
    print("Edges:", edges)
    print("\nDetected Communities (keep names consistent within each group!):")
    for idx, group in enumerate(find_communities(edges), 1):
        print(f"  Community {idx}: {group}")