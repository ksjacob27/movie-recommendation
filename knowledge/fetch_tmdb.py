"""
Builds a richer knowledge/movies.json from TMDB (popular + top-rated movies),
including cast, director, keywords, runtime, and rating, so the RAG catalog
supports both better recommendations and deeper factual Q&A.

Run:
    TMDB_API_KEY=... python knowledge/fetch_tmdb.py [num_pages_per_list]
"""
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

HERE = Path(__file__).parent
BASE_URL = "https://api.themoviedb.org/3"
PAGES_PER_LIST = int(sys.argv[1]) if len(sys.argv) > 1 else 10  # ~20 movies/page


def _get(path: str, api_key: str, **params) -> dict:
    resp = requests.get(f"{BASE_URL}{path}", params={"api_key": api_key, **params}, timeout=15)
    resp.raise_for_status()
    return resp.json()


def _collect_ids(api_key: str) -> list[int]:
    ids: dict[int, None] = {}
    for endpoint in ("movie/popular", "movie/top_rated"):
        for page in range(1, PAGES_PER_LIST + 1):
            data = _get(f"/{endpoint}", api_key, page=page, language="en-US")
            for m in data.get("results", []):
                ids.setdefault(m["id"], None)
            time.sleep(0.05)
    return list(ids.keys())


def _fetch_movie(movie_id: int, api_key: str) -> dict | None:
    data = _get(
        f"/movie/{movie_id}",
        api_key,
        append_to_response="credits,keywords",
        language="en-US",
    )

    if not data.get("release_date") or not data.get("overview"):
        return None

    genres = "/".join(g["name"] for g in data.get("genres", [])) or "Unknown"

    crew = data.get("credits", {}).get("crew", [])
    director = next((c["name"] for c in crew if c.get("job") == "Director"), None)

    cast = [c["name"] for c in data.get("credits", {}).get("cast", [])[:5]]

    keywords = [k["name"] for k in data.get("keywords", {}).get("keywords", [])[:10]]

    return {
        "title": data["title"],
        "year": int(data["release_date"][:4]),
        "genre": genres,
        "summary": data["overview"],
        "director": director,
        "cast": cast,
        "keywords": keywords,
        "runtime_minutes": data.get("runtime"),
        "rating": data.get("vote_average"),
    }


def main() -> None:
    api_key = os.environ.get("TMDB_API_KEY")
    if not api_key:
        raise SystemExit("TMDB_API_KEY must be set in the environment")

    print("Collecting candidate movie IDs from popular + top-rated lists...")
    ids = _collect_ids(api_key)
    print(f"Found {len(ids)} unique candidates. Fetching full details...")

    movies = []
    for i, movie_id in enumerate(ids, start=1):
        try:
            movie = _fetch_movie(movie_id, api_key)
        except requests.HTTPError as e:
            print(f"  [{i}/{len(ids)}] skipping id {movie_id}: {e}")
            continue
        if movie and movie["director"]:
            movies.append(movie)
        if i % 25 == 0:
            print(f"  [{i}/{len(ids)}] fetched, {len(movies)} kept so far")
        time.sleep(0.03)

    movies.sort(key=lambda m: (-m["rating"], m["title"]))

    out_path = HERE / "movies.json"
    import json
    out_path.write_text(json.dumps(movies, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {len(movies)} movies to {out_path}")


if __name__ == "__main__":
    main()
