"""Configuration from environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RECORDS_DIR = DATA_DIR / "records"
KB_DIR = PROJECT_ROOT / "kb"
INDEX_PATH = DATA_DIR / "index.json"
VECTOR_INDEX_PATH = DATA_DIR / "vector_index"

# Ensure dirs exist
RECORDS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
KB_DIR.mkdir(parents=True, exist_ok=True)

# LLM
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # openai | ollama
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
if not OPENAI_API_KEY:
    _key_file = PROJECT_ROOT / "api_key.txt"
    if _key_file.exists():
        OPENAI_API_KEY = _key_file.read_text().strip()
# 阿里云百炼 OpenAI 兼容接口；用 .env 可覆盖
OPENAI_BASE_URL = os.getenv(
    "OPENAI_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1",
)
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "qwen-plus")  # 百炼: qwen-plus / qwen-turbo
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama2")

# RAG
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "3"))
USE_SOCRATIC_LLM = os.getenv("USE_SOCRATIC_LLM", "false").lower() == "true"
