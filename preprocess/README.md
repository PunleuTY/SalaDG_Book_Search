# Preprocessing and Indexing

This component covers Tasks 1–4. It prepares Khmer and English book metadata, builds the vocabulary and inverted index, and makes the generated index available to the retrieval component.

## How to use

Use Python 3.11 or newer. From the project root, install KhmerNLTK in your active Python environment and run the complete pipeline:

```powershell
python -m pip install khmer-nltk
python -m preprocess
```

The complete pipeline removes stopwords by default. To keep them for an experiment, add `--no-remove-stopwords`. When new books have been added to `data/processed/books_graded.jsonl`, rerun `python -m preprocess`. The pipeline rebuilds from the current dataset and replaces its four outputs after validation succeeds.

## Pipeline workflow

```text
books_graded.jsonl
        ↓
Text Preprocessing
        ↓
books_tokenized.jsonl
        ↓
Vocabulary Construction
        ↓
vocabulary.json
        ↓
Inverted Index Construction
        ↓
inverted_index.json + document_stats.json
```

Preprocessing keeps searchable fields separate and preserves the original book IDs. The vocabulary assigns a term ID to each unique token and records its frequencies across the collection. Index construction uses both the tokenized books and the vocabulary to build postings and calculate document lengths.

## Retrieval integration

```python
from preprocess import load_index, preprocess_text

index = load_index()
query_tokens = preprocess_text("mathematics grade 12", remove_stopwords=True)
```

Load the index once and reuse it across queries. The loaded object provides `vocabulary`, `postings`, `document_stats`, `document_count`, and `average_document_length`, plus `get_postings(term_id)` and `get_document_stats(book_id)`. Use the same stopword setting for queries and the build.
