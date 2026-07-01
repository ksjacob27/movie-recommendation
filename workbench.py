import os
from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.os import AgentOS
from agno.tools.workspace import Workspace
from agno.tools.exa import ExaTools
from dotenv import load_dotenv
from agno.team import Team
from agno.team.mode import TeamMode
from agno.os.interfaces.agui import AGUI



load_dotenv()

# researcher_tools = [Workspace(".")]
# if os.getenv("EXA_API_KEY"):
#     researcher_tools.append(ExaTools(all=True, show_results=True))

researcher = Agent(
    name="Researcher",
    model="openai:gpt-4o",
    tools=[ExaTools(all=True, show_results=True)],
)

recommender = Agent(
    name="Recommender",
    model="openai:gpt-4o",
    tools=[Workspace("."),],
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
                          "Firstly, use the researcher agent to search most popular movies for the genre that the user requests",
                          "Then, use the recommender agent to reason what the user would most likely enjoy based on the researcher's findings and the user's preferences."
                          "Finally give the user a recommendation of 3 movies, with a brief explanation for each recommendation."                          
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