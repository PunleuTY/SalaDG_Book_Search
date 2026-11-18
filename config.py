import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent

API_URL = os.getenv("SALA_API_URL", "https://api.saladigital.org/api/private")
LIMIT = int(os.getenv("SALA_LIMIT", "25"))
MAX_RETRIES = int(os.getenv("SALA_MAX_RETRIES", "3"))
RETRY_DELAY = float(os.getenv("SALA_RETRY_DELAY", "5"))
REQUEST_DELAY = float(os.getenv("SALA_REQUEST_DELAY", "1.5"))
RATE_LIMIT_DELAY = float(os.getenv("SALA_RATE_LIMIT_DELAY", "60"))
OUTPUT_RAW_FILE = Path(os.getenv("SALA_OUTPUT", ROOT / "data" / "raw" / "books.jsonl"))
CHECKPOINT_PATH = Path(os.getenv("SALA_CHECKPOINT", ROOT / "data" / "raw" / "checkpoint.json"))
