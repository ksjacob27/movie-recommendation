import os
from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.openai import OpenAIChat
from agno.os import AgentOS
from agno.tools.exa import ExaTools
from dotenv import load_dotenv
from agno.team import Team
from agno.team.mode import TeamMode
from agno.os.interfaces.agui import AGUI

load_dotenv()

researcher = Agent(
    name="Researcher",
    model=OpenAIChat(id="gpt-5-nano", reasoning_effort="minimal"),
    tools=[ExaTools(all=True, show_results=True)],
    instructions=["Search the live web for what's currently popular or trending for the requested genre.",
                  "This is a signal for what's culturally relevant right now, not a source of plot details."],
)


recommender = Agent(
    name="Recommender",
    model=OpenAIChat(id="gpt-5-nano", reasoning_effort="minimal"),
    instructions=["Recommend movies that match the user's request based on your general knowledge.",
                  "Only make factual claims about a movie's plot/genre/year that you are confident are accurate.",
                  "If you don't have a good match, say so honestly instead of inventing one."],
)

team = Team(name="Movie Recommendation Team",
            model=OpenAIChat(id="gpt-5-nano", reasoning_effort="minimal"),
            members=[researcher, recommender],
            mode=TeamMode.coordinate,
            db=SqliteDb(db_file=os.getenv("DB_FILE", "workbench.db")),
            enable_agentic_memory=True,           # remembers across sessions
            add_history_to_context=True,          # add past runs to context
            num_history_runs=3,
            instructions=["You are the coordinator of a movie recommendation system.",
                          "Firstly, use the researcher agent to search what's currently popular or trending for the genre the user requests. This is only signal for taste/framing, never a source of movies to recommend.",
                          "Then, use the recommender agent to reason about what the user would most likely enjoy based on the researcher's trend findings and the user's stated preferences.",
                          "Finally give the user a recommendation of 3 movies.",
                          "If the user later asks about a specific movie by name (e.g. a follow-up question), have the recommender agent answer using its general knowledge.",
                          ],
            )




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