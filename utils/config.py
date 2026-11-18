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
GRADED_OUTPUT_FILE = Path(
    os.getenv("SALA_GRADED_OUTPUT", CLEANED_DATA_DIR / "books_graded.jsonl")
)

LINK_CACHE_FILE = Path(
    os.getenv("SALA_LINK_CACHE", ROOT / "data" / "cache" / "file_links.json")
)
LINK_CACHE_TTL = float(os.getenv("SALA_LINK_TTL", "604800"))
LINK_CHECK_WORKERS = int(os.getenv("SALA_LINK_WORKERS", "16"))
LINK_CHECK_TIMEOUT = float(os.getenv("SALA_LINK_TIMEOUT", "20"))
LINK_FAILURE_ABORT_RATIO = float(os.getenv("SALA_LINK_ABORT_RATIO", "0.5"))

REPORT_FILE = Path(os.getenv("SALA_REPORT", ROOT / "data" / "report.json"))

DEFAULT_CATEGORY = "General Work"

CATEGORY_DETAIL = {
    "Philosophy and Psychology": {
        "id": "6321e608f0f05713befe25b0",
        "title": {
            "kh": "ទស្សនវិជ្ជា និង​ចិត្ត​វិទ្យា",
            "en": "Philosophy and Psychology",
        },
    },
    "Social sciences": {
        "id": "6321e608f0f05713befe25a9",
        "title": {
            "kh": "វិទ្យាសាស្ត្រសង្គម",
            "en": "Social sciences",
        },
    },
    "Science": {
        "id": "6321e608f0f05713befe25a8",
        "title": {
            "kh": "វិទ្យាសាស្ត្រពិត",
            "en": "Science",
        },
    },
    "Language": {
        "id": "64dc84fd97e50596429fcac5",
        "title": {
            "kh": "ភាសា",
            "en": "Language",
        },
    },
    "Literature": {
        "id": "64dc8a4f97e50596429fd062",
        "title": {
            "kh": "អក្សរសិល្ប៍",
            "en": "Literature",
        },
    },
    "Technology": {
        "id": "64dc8a2b97e50596429fd028",
        "title": {
            "kh": "បច្ចេកវិទ្យា",
            "en": "Technology",
        },
    },
    "Geography and History": {
        "id": "64dc89cc97e50596429fcf6e",
        "title": {
            "kh": "ភូមិវិទ្យា និង​ប្រវត្តិវិទ្យា",
            "en": "Geography and History",
        },
    },
    "Religion": {
        "id": "64dc854a97e50596429fcb3f",
        "title": {
            "kh": "សាសនា",
            "en": "Religion",
        },
    },
    "Art and Recreation": {
        "id": "6321e608f0f05713befe25a5",
        "title": {
            "kh": "សិល្បៈ និងការកំសាន្ដបែបអប់រំ",
            "en": "Art and Recreation",
        },
    },
    "Digital Literacy": {
        "id": "64cc76213f4e5725a816a87a",
        "title": {
            "kh": "អក្ខរកម្មឌីជីថល",
            "en": "Digital Literacy",
        },
    },
    "General Work": {
        "id": "64dc89dc97e50596429fcfa2",
        "title": {
            "kh": "ស្នាដៃទូទៅ",
            "en": "General Work",
        },
    },
}

CATEGORY_RULES = {
    "Philosophy and Psychology": [
        "ទស្សនវិជ្ជា", "ទស្សនៈ", "ទស្សនទាន",
        "ចិត្តវិទ្យា", "ចិត្ត", "អារម្មណ៍", "ឥន្ទ្រីយារម្មណ៍", "ប្រត្យក្សារម្មណ៍",
        "ជីវិត", "គុណធម៌", "សីលធម៌", "ទម្លាប់", "អប់រំខ្លួន",
        "គ្រប់គ្រងកំហឹង", "អភិវឌ្ឍខ្លួន", "ខ្លួនទីពឹងខ្លួន", "វាសនា",
    ],
    "Social sciences": [
        "គ្រូ", "គ្រូបង្រៀន", "បង្រៀន", "ថ្នាក់រៀន",
        "សិស្ស", "ការសិក្សា", "ការបង្រៀន", "វាយតម្លៃ",
        "គោលនយោបាយ", "នយោបាយ", "ប្រព័ន្ធអប់រំ", "អប់រំ",
        "អាជីព", "ការងារ", "មគ្គុទ្ទេសក៍", "ប្រឹក្សា",
        "framework", "policy", "government", "education system",
        "សេដ្ឋកិច្ច", "ច្បាប់", "សង្គម",
    ],
    "Science": [
        "គណិត", "គណិតវិទ្យា", "ដេរីវេ", "អនុគមន៍", "សមីការ", "លំហាត់",
        "រូបវិទ្យា", "កម្តៅ", "ថាមពល",
        "គីមី", "អាតូម", "ម៉ូលេគុល", "អាស៊ីត", "ធាតុគីមី",
        "ផែនដី", "ជីវវិទ្យា", "វិទ្យាសាស្ត្រ", "មេកានិច", "អគ្គិសនី",
    ],
    "Language": [
        "សៀវភៅ", "ភាសា", "អាន", "សរសេរ", "វេយ្យាករណ៍",
        "ពាក្យ", "អក្សរ", "អត្ថបទ", "ការនិយាយ", "ខ្មែរ", "អង់គ្លេស",
    ],
    "Literature": [
        "ប្រឡោម", "កំណាព្យ", "រឿង", "និទាន",
        "អត្ថបទអាន", "រឿងព្រេង", "សៀវភៅអាន", "អក្សរសិល្ប៍",
    ],
    "Technology": [
        "software", "app", "video", "editor",
        "php", "mysql", "python", "code", "programming",
        "digital", "technology", "ict", "data", "system",
        "កុំព្យូទ័រ", "បច្ចេកវិទ្យា",
    ],
    "Geography and History": [
        "ប្រវត្តិ", "ប្រវត្តិសាស្ត្រ", "ភូមិវិទ្យា",
        "ប្រទេស", "តំបន់", "អាស៊ាន", "ក្រសួង", "ផែនទី",
    ],
    "Religion": [
        "សាសនា", "ព្រះពុទ្ធ", "ធម៌", "សីល", "វិន័យ", "បួស",
    ],
    "Art and Recreation": [
        "សិល្បៈ", "តន្ត្រី", "គំនូរ", "កីឡា", "ហាត់ប្រាណ", "កំសាន្ត",
    ],
    "Digital Literacy": [
        "អក្ខរកម្មឌីជីថល", "internet", "online", "safety", "cyber",
    ],
    "General Work": [
        "ស្នាដៃទូទៅ", "ទូទៅ", "ចំណេះដឹង",
    ],
}
