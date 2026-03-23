import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST  = os.getenv("OLLAMA_HOST",  "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "devstral-small-2:24b-cloud")
MCP_PORT     = int(os.getenv("MCP_PORT", "8050"))