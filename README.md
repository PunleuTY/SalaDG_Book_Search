# SalaDG_Book_Search

## Getting Started

### Prerequisites

- [Git](https://git-scm.com/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Node.js](https://nodejs.org/) (for the website)

### Clone and set up the environment

```bash
git clone https://github.com/PunleuTY/SalaDG_Book_Search.git
cd SalaDG_Book_Search
uv sync
```

`uv sync` creates the `.venv` virtual environment and installs all project dependencies.

### Activate the environment (optional with `uv run`)

`uv sync` does not activate `.venv` automatically.

macOS / Linux:

```bash
source .venv/bin/activate
```

Git Bash (Windows):

```bash
source .venv/Scripts/activate
```

PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Run the pipeline

From the project root:

```bash
uv run python pipeline
```

This runs `fetch → clean → grade` in order, logs progress for each stage, and writes outputs to `data/raw` and `data/processed`. Reports are appended to `data/report.json`.

### Build the index and database

Run these after the pipeline. If you received the team's `data/` folder with an index, only the second command is needed.

```bash
uv run python -m preprocess              # tokens, vocabulary and inverted index
uv run python scripts/build_sqlite.py    # data/books.sqlite, used by the website
```

### Start the search application

Use two terminals, both starting from the project root.

```bash
uv run uvicorn backend.main:app --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Open the address printed by the second command (normally http://localhost:5173).

Search methods in the app:

| Method | Behaviour |
| --- | --- |
| BM25 (default) | Ranked; Khmer and English equivalents count as one concept |
| TF-IDF | Ranked baseline with cosine similarity |
| Boolean | Exact matching with `AND`, `OR`, `NOT` and parentheses, e.g. `mathematics AND NOT physics`; most viewed first |

### Run the tests and evaluation

```bash
uv run python -m unittest discover -s retrieval/tests -t .
uv run python -m unittest evaluation.test_metrics
uv run python -m evaluation.compare_grouped
```

### Link validation

Cleaning checks every unique PDF link and retries invalid links against known SalaDG API patterns. Recovered links are kept; books whose links cannot be recovered are dropped. Results are cached for 7 days in `data/cache/file_links.json`, so repeat runs skip network checks. Cleaning aborts instead of dropping records if more than 50% of links fail.

Optional environment overrides: `SALA_LINK_TTL` (seconds), `SALA_LINK_WORKERS`, `SALA_LINK_TIMEOUT`, and `SALA_LINK_ABORT_RATIO`.
