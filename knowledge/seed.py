"""
Seeds the movie knowledge base with real OpenAI embeddings.

Run once (or whenever knowledge/movies.json changes):
    OPENAI_API_KEY=... python knowledge/seed.py
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from knowledge.kb import get_knowledge

HERE = Path(__file__).parent


def main() -> None:
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY must be set in the environment")

    movies = json.loads((HERE / "movies.json").read_text())
    kb = get_knowledge()

    for movie in movies:
        cast = ", ".join(movie.get("cast", []))
        keywords = ", ".join(movie.get("keywords", []))
        text = (
            f"{movie['title']} ({movie['year']}, {movie['genre']}).\n"
            f"Directed by {movie.get('director', 'Unknown')}. Starring: {cast}.\n"
            f"Runtime: {movie.get('runtime_minutes', 'Unknown')} minutes. Rating: {movie.get('rating', 'Unknown')}/10.\n"
            f"Themes/keywords: {keywords}.\n"
            f"Summary: {movie['summary']}"
        )
        kb.insert(
            name=movie["title"],
            text_content=text,
            metadata={
                "title": movie["title"],
                "year": movie["year"],
                "genre": movie["genre"],
                "director": movie.get("director"),
                "rating": movie.get("rating"),
            },
            upsert=True,
        )

    print(f"Seeded {len(movies)} movies into the '{kb.vector_db.collection_name}' collection.")


if __name__ == "__main__":
    main()
