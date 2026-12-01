"""Параметры запроса и пути к входным материалам эксперимента."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRIEFS_PATH = ROOT / "data" / "briefs.csv"
SCHEMA_PATH = ROOT / "data" / "item.schema.json"
PROMPT_PATH = ROOT / "prompts" / "item.txt"
MODEL = "qwen2.5:7b"
OLLAMA_URL = "http://127.0.0.1:11434"
BASE_SEED = 23

# Одинаковые для двух вариантов настройки ограничивают контекст и длину ответа.
OPTIONS = {"temperature": 0.6, "num_ctx": 4096, "num_predict": 350}
