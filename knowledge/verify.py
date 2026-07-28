"""
Programmatic grounding check for the Team's final response.

Prompt instructions alone don't reliably stop the coordinator from blending
in movies the Researcher found on the live web but that the Recommender
never actually retrieved from the catalog (confirmed live: "Trolls Band
Together" and "Migration" both slipped through despite explicit instructions
telling the coordinator not to do this). This checks the actual output
against the actual catalog, after the fact, instead of trusting the prompt.

Heuristic: the Team's responses consistently bold each recommended title as
**Title (Year)** or **Title**, so we extract bolded spans and compare them
against the real catalog. This is not a general-purpose claim extractor —
it's a lightweight check purpose-built for this app's response format.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
# Only match bold text in the title position of a numbered list item
# ("1. **Title**"), not every bold span (responses also bold field labels
# like "**Genre:**" / "**Description:**", which aren't titles).
_TITLE_PATTERN = re.compile(r"^\s*\d+\.\s*\*\*(.+?)\*\*", re.MULTILINE)
_TRAILING_PUNCT = re.compile(r"[:\s]+$")


def _catalog_titles() -> set[str]:
    movies = json.loads((HERE / "movies.json").read_text())
    return {m["title"].strip().lower() for m in movies}


def _clean_title(raw: str) -> str:
    # Strip any "(year, genre...)" or "(year)" parenthetical, wherever the model put it,
    # then trailing punctuation left over (e.g. "Coco (2017, Animation/Family):").
    without_parens = re.sub(r"\s*\([^)]*\)", "", raw)
    return _TRAILING_PUNCT.sub("", without_parens).strip()


def check_grounding(response_text: str) -> dict:
    catalog = _catalog_titles()
    candidates = [_clean_title(m) for m in _TITLE_PATTERN.findall(response_text)]
    candidates = [c for c in candidates if c]

    matched = [c for c in candidates if c.lower() in catalog]
    ungrounded = [c for c in candidates if c.lower() not in catalog]

    return {
        "candidates": candidates,
        "matched": matched,
        "ungrounded": ungrounded,
        "grounded": len(ungrounded) == 0,
    }
