"""
Shared factory for the movie knowledge base, used by both the seeding
script (knowledge/seed.py) and the live app (workbench.py) so they agree
on the same vector store configuration.
"""
from agno.knowledge.embedder.openai import OpenAIEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.chroma import ChromaDb

CHROMA_PATH = "tmp/chromadb"
COLLECTION = "movies"
EMBED_MODEL = "text-embedding-3-small"


def get_knowledge() -> Knowledge:
    vector_db = ChromaDb(
        collection=COLLECTION,
        embedder=OpenAIEmbedder(id=EMBED_MODEL),
        path=CHROMA_PATH,
        persistent_client=True,
    )
    return Knowledge(
        name="Movie Catalog",
        description="Curated catalog of movies with plot summaries, for grounded recommendations.",
        vector_db=vector_db,
    )
