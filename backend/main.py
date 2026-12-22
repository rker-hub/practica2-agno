
from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.knowledge.knowledge import Knowledge
from agno.knowledge.embedder.ollama import OllamaEmbedder
from agno.models.ollama import Ollama
from agno.os import AgentOS
from agno.tools.websearch import WebSearchTools
from agno.vectordb.qdrant import Qdrant

# Base de datos de sesiones
db = SqliteDb(
    db_file="backend/agentos.db"
)

# Base de datos de información de documentos
contents_db = SqliteDb(
    db_file="backend/knowledge.db"
)

# Conexión con Qdrant y Ollama Embeddings
knowledge = Knowledge(
    name="documentos_academicos",
    description="Base de conocimientos para documentos académicos",
    vector_db=Qdrant(
        collection="documentos_academicos",
        url="http://localhost:6333",
        embedder=OllamaEmbedder(
            id="nomic-embed-text",
            dimensions=768,
            host="http://localhost:11434",
        ),
    ),
    contents_db=contents_db,
)

# Crear el agente académico
asistente = Agent(
    id="asistente-academico",
    name="Asistente Academico",
    model=Ollama(
        id="llama3.2:3b",
        host="http://localhost:11434",
        api_key=None,
    ),
    db=db,
    knowledge=knowledge,
    search_knowledge=True,
    tools=[WebSearchTools()],
    instructions=[
        "Eres un asistente académico.",
        "Responde de forma clara y sencilla.",
        "Ayuda con temas de programación y tecnología.",
        "Cuando el usuario pregunte sobre los documentos cargados, "
        "busca primero en la base de conocimientos.",
        "No inventes información que no esté en los documentos.",
    ],
    add_history_to_context=True,
    markdown=True,
)

# Registrar agente y base de conocimientos
agent_os = AgentOS(
    agents=[asistente],
    knowledge=[knowledge],
)

app = agent_os.get_app()

if __name__ == "__main__":
    agent_os.serve(app="main:app", reload=True)

