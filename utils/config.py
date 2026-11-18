import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

API_URL = os.getenv("SALA_API_URL", "https://api.saladigital.org/api/private")
LIMIT = int(os.getenv("SALA_LIMIT", "25"))
MAX_RETRIES = int(os.getenv("SALA_MAX_RETRIES", "3"))
RETRY_DELAY = float(os.getenv("SALA_RETRY_DELAY", "5"))
REQUEST_DELAY = float(os.getenv("SALA_REQUEST_DELAY", "1.5"))
RATE_LIMIT_DELAY = float(os.getenv("SALA_RATE_LIMIT_DELAY", "60"))
OUTPUT_RAW_FILE = Path(os.getenv("SALA_OUTPUT", ROOT / "data" / "raw" / "books.jsonl"))
CHECKPOINT_PATH = Path(os.getenv("SALA_CHECKPOINT", ROOT / "data" / "raw" / "checkpoint.json"))

CLEANED_DATA_DIR = Path(os.getenv("SALA_CLEANED_DIR", ROOT / "data" / "processed"))
CLEANED_OUTPUT_FILE = Path(
    os.getenv("SALA_CLEANED_OUTPUT", CLEANED_DATA_DIR / "books_cleaned.jsonl")
)

REPORT_FILE = Path(os.getenv("SALA_REPORT", ROOT / "data" / "report.json"))
