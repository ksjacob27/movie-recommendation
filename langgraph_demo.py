"""
Small standalone exploration of LangGraph, separate from the Agno-based
movie recommender in workbench.py.

Given a movie title, looks it up via the TMDB API and uses an LLM node to
turn the raw API response into a natural-language answer.

    TMDB_API_KEY=... OPENAI_API_KEY=... python langgraph_demo.py "Nobody"
"""
import os
import sys
from typing import TypedDict

import requests
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

load_dotenv()

TMDB_BASE_URL = "https://api.themoviedb.org/3"


class MovieInfoState(TypedDict):
    query: str
    tmdb_data: dict | None
    response: str
    llm_failed: bool


def fetch_movie(state: MovieInfoState) -> MovieInfoState:
    api_key = os.environ["TMDB_API_KEY"]

    search = requests.get(
        f"{TMDB_BASE_URL}/search/movie",
        params={"api_key": api_key, "query": state["query"]},
        timeout=15,
    ).json()

    results = search.get("results") or []
    if not results:
        return {**state, "tmdb_data": None}

    movie_id = results[0]["id"]
    details = requests.get(
        f"{TMDB_BASE_URL}/movie/{movie_id}",
        params={"api_key": api_key, "append_to_response": "credits", "language": "en-US"},
        timeout=15,
    ).json()

    crew = details.get("credits", {}).get("crew", [])
    director = next((c["name"] for c in crew if c.get("job") == "Director"), "Unknown")
    cast = [c["name"] for c in details.get("credits", {}).get("cast", [])[:5]]

    return {
        **state,
        "tmdb_data": {
            "title": details.get("title"),
            "year": (details.get("release_date") or "????")[:4],
            "genres": [g["name"] for g in details.get("genres", [])],
            "overview": details.get("overview"),
            "director": director,
            "cast": cast,
            "runtime_minutes": details.get("runtime"),
            "rating": details.get("vote_average"),
        },
    }


def summarize(state: MovieInfoState) -> MovieInfoState:
    if state["tmdb_data"] is None:
        return {**state, "response": f"Couldn't find a movie called \"{state['query']}\" on TMDB."}

    llm = ChatOpenAI(model="gpt-4o", temperature=0.3)
    data = state["tmdb_data"]
    prompt = (
        "Write a short, friendly 3-4 sentence summary of this movie for someone "
        f"asking about it, using only the facts given.\n\n{data}"
    )
    result = llm.invoke(prompt)
    return {**state, "response": result.content}


graph = StateGraph(MovieInfoState)
graph.add_node("fetch_movie", fetch_movie)
graph.add_node("summarize", summarize)
graph.add_edge(START, "fetch_movie")
graph.add_edge("fetch_movie", "summarize")
graph.add_edge("summarize", END)
app = graph.compile()


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python langgraph_demo.py "<movie title>"')
    query = " ".join(sys.argv[1:])

    result = app.invoke({"query": query, "tmdb_data": None, "response": ""})
    print(result["response"])


if __name__ == "__main__":
    main()
