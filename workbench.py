import os
from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.os import AgentOS
from agno.tools.exa import ExaTools
from dotenv import load_dotenv
from agno.team import Team
from agno.team.mode import TeamMode
from agno.os.interfaces.agui import AGUI

from knowledge.kb import get_knowledge

load_dotenv()

researcher = Agent(
    name="Researcher",
    model="openai:gpt-4o",
    tools=[ExaTools(all=True, show_results=True)],
    instructions=["Search the live web for what's currently popular or trending for the requested genre.",
                  "This is a signal for what's culturally relevant right now, not a source of plot details."],
)

# Grounded in a curated, embedded movie catalog via Agno's built-in RAG search
# (real OpenAI embeddings + a persistent Chroma vector store, see knowledge/kb.py).
recommender = Agent(
    name="Recommender",
    model="openai:gpt-4o",
    knowledge=get_knowledge(),
    search_knowledge=True,
    instructions=["Use knowledge search to find and recommend movies from the catalog that match the user's request.",
                  "Only make factual claims about a movie's plot/genre/year that are supported by the retrieved catalog entry.",
                  "If the catalog has no good match, say so honestly instead of inventing one."],
)

team = Team(name="Movie Recommendation Team",
            model="openai:gpt-4o",
            members=[researcher, recommender],
            mode=TeamMode.coordinate,
            db=SqliteDb(db_file=os.getenv("DB_FILE", "workbench.db")),
            enable_agentic_memory=True,           # remembers across sessions
            add_history_to_context=True,          # add past runs to context
            num_history_runs=3,
            instructions=["You are the coordinator of a movie recommendation system.",
                          "Firstly, use the researcher agent to search what's currently popular or trending for the genre the user requests. This is only signal for taste/framing, never a source of movies to recommend.",
                          "Then, use the recommender agent to do a grounded semantic search over the curated movie catalog and reason what the user would most likely enjoy based on the researcher's trend findings and the user's stated preferences.",
                          "Finally give the user a recommendation of 3 movies. Every single movie you recommend MUST be one the recommender agent returned from the catalog search. Never recommend a movie that only appeared in the researcher's web results and not in the recommender's catalog results.",
                          "If the user later asks about a specific movie by name (e.g. a follow-up question), first have the recommender agent check whether it exists in the catalog. You may still answer using general knowledge, but explicitly tell the user whether or not that movie is in the curated catalog.",
                          ],
            )



# Serve via AgentOS, get streaming, auth, session isolation, API endpoints
# Origins allowed to call this API. In production set CORS_ALLOWED_ORIGINS to
# your deployed frontend URL(s), comma-separated (e.g. "https://movies.example.com").
_default_origins = "http://localhost:5175,http://127.0.0.1:5175"
cors_allowed_origins = [
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", _default_origins).split(",")
    if o.strip()
]

agent_os = AgentOS(agents=[researcher, recommender], teams=[team], interfaces= [AGUI(team=team)], cors_allowed_origins=cors_allowed_origins, tracing=True)
app = agent_os.get_app()

if __name__ == "__main__":
    agent_os.serve(app="workbench:app", reload=True)