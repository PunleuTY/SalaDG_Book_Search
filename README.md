# SalaDG_Book_Search

## Getting Started

### Prerequisites

- [Git](https://git-scm.com/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

### Clone and set up the environment

```bash
git clone https://github.com/PunleuTY/SalaDG_Book_Search.git
cd SalaDG_Book_Search
uv sync
```

`uv sync` creates the `.venv` virtual environment and installs all project dependencies.

### Activate the environment

`uv sync` does not activate `.venv` automatically.

Git Bash:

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
python pipeline
```

This runs `fetch → clean → grade` in order, logs progress for each stage, and writes outputs to `data/raw` and `data/processed`. Reports are appended to `data/report.json`.

### Link validation

Cleaning checks every unique PDF link and retries invalid links against known SalaDG API patterns. Recovered links are kept; books whose links cannot be recovered are dropped. Results are cached for 7 days in `data/cache/file_links.json`, so repeat runs skip network checks. Cleaning aborts instead of dropping records if more than 50% of links fail.

Optional environment overrides: `SALA_LINK_TTL` (seconds), `SALA_LINK_WORKERS`, `SALA_LINK_TIMEOUT`, and `SALA_LINK_ABORT_RATIO`.
