"""
Runs the real Team from workbench.py directly, no Docker/AgentOS/frontend needed.

    OPENAI_API_KEY=... EXA_API_KEY=... python knowledge/demo.py "a mind-bending sci-fi movie"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from workbench import team
from knowledge.verify import check_grounding


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python knowledge/demo.py "<your request>"')
    query = " ".join(sys.argv[1:])

    response = team.run(query)
    print(response.content)

    report = check_grounding(response.content)
    print("\n--- Grounding check (post-hoc, against knowledge/movies.json) ---")
    print(f"Recommended titles found: {report['candidates']}")
    if report["grounded"]:
        print("All recommended titles are in the catalog.")
    else:
        print(f"UNGROUNDED — not in catalog: {report['ungrounded']}")


if __name__ == "__main__":
    main()
