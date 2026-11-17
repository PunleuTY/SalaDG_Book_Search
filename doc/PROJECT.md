# Design and Implementation of an Information Retrieval System for Khmer Educational Resources on Sala Digital

## 1. Project Overview

This project aims to design and implement an Information Retrieval (IR) system for searching educational books from the Sala Digital platform.

The system will collect book metadata, process Khmer and English text, construct an inverted index, and retrieve relevant books using fundamental Information Retrieval techniques.

The core focus is on understanding and implementing:

- Document representation and preprocessing
- Vocabulary and inverted index construction
- TF-IDF and cosine similarity (baseline ranking)
- BM25 ranking (primary candidate)
- Comparison of TF-IDF and BM25
- Khmer–English bilingual query expansion
- Information Retrieval evaluation

The final application will be a simple website that allows users to search, view book information, and download original PDF files.

## 2. Project Objectives

1. Collect educational book metadata from Sala Digital.
2. Build an automated pipeline for fetching, cleaning, preprocessing, and storing data.
3. Implement Khmer and English text preprocessing.
4. Construct a vocabulary and inverted index for efficient retrieval.
5. Implement TF-IDF with cosine similarity and BM25 ranking.
6. Compare TF-IDF and BM25 using the same document collection and evaluation dataset.
7. Support cross-language retrieval through dictionary-based Khmer–English query expansion.
8. Evaluate retrieval effectiveness and the impact of query expansion.
9. Develop a simple search website for viewing and downloading educational books.

## 3. Data Source and Document Collection

### 3.1 Data Source

- Platform: Sala Digital
- Website: https://sala.moeys.gov.kh/
- Data source: GraphQL API
- Main GraphQL operation: `getAllBooks`

The API provides book metadata, including titles, authors, categories, subjects, publication information, file URLs, and other related information.

### 3.2 Document Collection

Each book will be treated as one document in the Information Retrieval system.

Relevant fields include:

- Book ID
- Title
- Author
- Prepared by
- Category
- Subcategories
- Tags
- Taxonomies
- Organization
- Language
- Publication year
- Number of pages
- File URL
- Thumbnail URL
- Creation and update timestamps
- Download availability
- View and download counts

The original API responses will be preserved as raw data for recovery, debugging, and future processing.

Example response from API for each book:

```json
{
  "id": "6afc33c8c30ad48a4fa0250b",
  "title": "Politique Enseignante 2026",
  "views": 120,
  "downloads": 3,
  "thumbnail": "https://api.saladigital.org/public/orgs/695351f900342bb5c9175a1c/images/476e2d10-6bc7-445a-ba1c-ca8e3f2c5452.jpg",
  "createdAt": "1794913224848",
  "file": "https://api.saladigital.org/public/orgs/695351f900342bb5c9175a1c/pdf/9bb45dca-25b0-4d44-be06-7ecc9f1791fa.pdf",
  "orgId": "695351f900342bb5c9175a1c",
  "slug": "00008173",
  "ownerId": "695351dd87b105efaa7180fe",
  "updatedAt": "1794917536727",
  "isUserRated": false,
  "language": "EN",
  "rate": null,
  "isDownloadable": true,
  "preparedBy": "MoEYS,UNESCO",
  "author": "នាយកដ្ឋានកិច្ចការវិក្រឹតការ",
  "publisher": null,
  "yearOfPublication": "2026",
  "pages": null,
  "fileSize": null,
  "likes": [],
  "subcategories": [
    {
      "title": {
        "kh": "វិទ្យាសាស្ដ្របណ្ណាល័យ",
        "en": "Library Science ",
        "__typename": "SubTitle"
      },
      "__typename": "Subcategory"
    },
    {
      "title": {
        "kh": "អង្គការ",
        "en": "Organization",
        "__typename": "SubTitle"
      },
      "__typename": "Subcategory"
    },
    {
      "title": {
        "kh": "កម្រង​សៀវភៅ",
        "en": "Book Series",
        "__typename": "SubTitle"
      },
      "__typename": "Subcategory"
    }
  ],
  "category": {
    "id": "64dc89dc97e50596429fcfa2",
    "title": {
      "kh": "ស្នាដៃទូទៅ",
      "en": "General Work",
      "__typename": "CategoryTitle"
    },
    "__typename": "Category"
  },
  "organization": {
    "id": "695351f900342bb5c9175a1c",
    "name": "នាយកដ្ឋានកិច្ចការវិក្រឹតការ",
    "isVerify": false,
    "logo": "https://api.saladigital.org/public/orgs/695351f900342bb5c9175a1c/images/02f1b068-84ce-485c-964c-dd0d0428db2a.jpg",
    "isSubscribed": false,
    "totalSubscribers": 22,
    "slug": "នាយកដ្ឋានកិច្ចការវិក្រឹតការ",
    "__typename": "Organization"
  },
  "owner": {
    "userId": "695351dc45e498d6ac8e8e85",
    "fullname": "នាយកដ្ឋានកិច្ចការវិក្រឹតការ",
    "avatar": "https://lh3.googleusercontent.com/a/ACg8ocL8EG0x1ThtZija_1hDYuKQ82WwUMDteyAGSwdjgLCkNaWPolE=s96-c",
    "username": "Department_of_Teacher_Development",
    "__typename": "User"
  },
  "tags": [
    {
      "id": "65726cf0a1e8078f763b1594",
      "title": "teacher policy",
      "__typename": "Tag"
    },
    {
      "id": "65b77293ee6c16f22e9cfb7c",
      "title": "teacher",
      "__typename": "Tag"
    },
    {
      "id": "65f9529cadc90a5864982604",
      "title": "teacher's guide book",
      "__typename": "Tag"
    }
  ],
  "taxonomies": [
    {
      "id": "6acc56fc6abfaf0d25f2a99e",
      "kind": "GRADE",
      "slug": "all-grade",
      "title": {
        "kh": "គ្រប់កម្រិតថ្នាក់",
        "en": "All Grade",
        "__typename": "TaxonomyTitle"
      },
      "__typename": "Taxonomy"
    },
    {
      "id": "6acc52e16abfaf0d25f2a8df",
      "kind": "LEVEL",
      "slug": "all-education-levels",
      "title": {
        "kh": "គ្រប់កម្រិតសិក្សា",
        "en": "All education levels",
        "__typename": "TaxonomyTitle"
      },
      "__typename": "Taxonomy"
    },
    {
      "id": "6a7951da620a6e388db29bc4",
      "kind": "SUBJECT",
      "slug": "education",
      "title": {
        "kh": "ការអប់រំ",
        "en": "Education",
        "__typename": "TaxonomyTitle"
      },
      "__typename": "Taxonomy"
    }
  ],
  "__typename": "Book"
}
```

### 3.3 Document Scope

The initial system will perform metadata-based retrieval, not full-text PDF retrieval.

Users will be able to search book metadata and access the original PDF through its URL. The system will not initially extract or index text inside PDF files.

## 4. Document Representation

### 4.1 Searchable Fields

The following fields will be processed and indexed:

- Title
- Author
- Prepared by
- Category
- Subcategories
- Tags
- Taxonomies
- Organization

Searchable fields will remain distinguishable to support field-based ranking.

For example, a match in the title should generally contribute more to the relevance score than a match in the organization name.

### 4.2 Structured Metadata

Other information will be stored separately in the database:

- Book ID
- Language
- Publication year
- Number of pages
- File size
- Views and downloads
- PDF URL
- Thumbnail URL
- Download availability
- Creation and update timestamps

These fields will support filtering, sorting, and displaying search results. Numerical metadata and URLs will not be treated as ordinary searchable text.

## 5. Data Pipeline

The project will implement an automated pipeline that handles the process from data collection to index construction.

The pipeline can be executed using:

```bash
python -m pipeline.run
```

### 5.1 Pipeline Architecture

```mermaid
flowchart TD
    A["Sala Digital GraphQL API"] --> B["Fetch Data"]
    B --> C["Raw Data Storage"]
    C --> D["Data Cleaning"]
    D --> E["Data Transformation"]
    E --> F["NLP Preprocessing"]
    F --> G["SQLite Database"]
    G --> H["Index Construction"]
    H --> I["Inverted Index"]
    I --> J["Pipeline Report"]
```

### 5.2 Pipeline Steps

**1. Data Fetching**

- Connect to the Sala Digital GraphQL API.
- Retrieve book records using `getAllBooks`.
- Handle pagination and API errors.
- Preserve original API responses.

**2. Data Cleaning**

- Remove duplicate records.
- Validate required fields.
- Handle missing and null values.
- Validate important URLs.
- Standardize inconsistent metadata.

**3. Data Transformation**

- Convert API responses into a consistent document structure.
- Extract searchable fields.
- Extract structured metadata.
- Prepare records for database storage.

**4. NLP Preprocessing**

- Normalize Khmer Unicode text.
- Normalize English text.
- Handle whitespace and punctuation.
- Apply Khmer and English tokenization.
- Remove appropriate stopwords.
- Normalize Khmer and Arabic numeral variations where applicable.

**5. Database Storage**

Store cleaned book records and their metadata in SQLite.

**6. Index Construction**

- Build the vocabulary.
- Calculate term frequencies.
- Construct the inverted index.
- Store document statistics required by ranking algorithms.

**7. Pipeline Reporting**

Generate a report containing:

- Total records fetched
- New and updated records
- Unchanged records
- Invalid and duplicate records
- Total documents stored
- Index construction statistics

The pipeline should support incremental updates so that new or modified records can be processed without unnecessarily reprocessing the entire dataset.

## 6. Information Retrieval Components

### 6.1 Text Preprocessing

The system will preprocess Khmer and English text before indexing and querying.

**Khmer preprocessing:**

- Unicode normalization
- Whitespace and punctuation normalization
- Khmer word segmentation
- Stopword handling
- Khmer numeral normalization where appropriate

**English preprocessing:**

- Lowercasing
- Tokenization
- Punctuation handling
- Stopword removal
- Optional stemming or lemmatization

The same preprocessing rules should be applied consistently to documents and user queries.

### 6.2 Vocabulary and Inverted Index

The vocabulary contains unique terms extracted from processed documents.

The inverted index maps each term to the documents containing it, along with information such as:

- Term ID
- Document ID
- Term frequency (TF)
- Field information
- Document frequency (DF)
- Document length statistics (per field and per document)

Example:

```text
mathematics
    -> Document 101
    -> Document 205
    -> Document 310

grade
    -> Document 101
    -> Document 205

គណិតវិទ្យា
    -> Document 150
    -> Document 220
```

This structure enables efficient document lookup and ranking.

### 6.3 TF-IDF and Cosine Similarity

Implement TF-IDF as the baseline ranking algorithm to calculate the importance of terms in documents.

Use cosine similarity to compare query vectors with document vectors and rank retrieved documents.

TF-IDF serves as the reference point against which BM25 is compared.

### 6.4 BM25

Implement BM25 as the primary candidate ranking algorithm.

BM25 considers:

- Term frequency
- Inverse document frequency
- Document length normalization
- Parameters such as `k1` and `b`

**Document length from metadata:** BM25 document length will be calculated from the processed searchable metadata fields (title, author, category, tags, taxonomies, and so on), not from the original PDF content. Because the system indexes metadata rather than full book text, documents are expected to be relatively short, and the impact of length normalization will be examined during evaluation.

Individual searchable fields will be preserved so that field-aware ranking can give more importance to matches in the title and category. The system will experiment with `k1` and `b` values and with field weighting to determine their effect on relevance.

### 6.5 Khmer–English Bilingual Query Expansion

The system will support cross-language retrieval through **dictionary-based bilingual query expansion**.

This allows a user to search in Khmer and retrieve relevant English metadata, or search in English and retrieve Khmer metadata.

This feature uses curated vocabulary and rule-based normalization. It does not use semantic embeddings or neural semantic search.

**A. Query Normalization**

Normalize queries before expansion using the same preprocessing rules applied to documents.

Examples:

- Khmer Unicode normalization
- Whitespace normalization
- Consistent tokenization
- Khmer and Arabic numeral normalization where appropriate

**B. Bilingual Dictionary**

Maintain a curated dictionary of equivalent educational terms.

Example:

```json
{
  "គណិតវិទ្យា": ["mathematics", "math"],
  "វិទ្យាសាស្ត្រ": ["science"],
  "រូបវិទ្យា": ["physics"],
  "គីមីវិទ្យា": ["chemistry"],
  "ជីវវិទ្យា": ["biology"]
}
```

The dictionary should support lookup in both directions.

**C. Grade and Classification Normalization**

Recognize common variations in grade expressions.

For example:

```text
Khmer:
    ថ្នាក់ទី១២
    ទី១២

English:
    Grade 12
```

These expressions can be mapped to a common grade concept. The system should avoid treating a grade number as an unrestricted standalone search term.

**D. Query Expansion Example**

Original query:

```text
គណិតវិទ្យាទី១២
```

The query processor identifies:

- Subject: គណិតវិទ្យា
- Grade: ទី១២

It expands the query into equivalent terms:

```text
Subject:
    គណិតវិទ្យា
    mathematics
    math

Grade:
    ទី១២
    ថ្នាក់ទី១២
    Grade 12
```

This enables the system to retrieve documents such as:

```text
គណិតវិទ្យា ថ្នាក់ទី១២
Mathematics Grade 12
Grade 12 Mathematics
```

**E. Ranking Integration**

Expanded terms will be passed into both ranking algorithms, TF-IDF with cosine similarity and BM25, so their effect can be compared consistently.

Original query terms should generally receive the strongest contribution, while bilingual equivalents and normalized variants provide additional matching opportunities.

The system should avoid giving every expanded term equal importance because excessive expansion can introduce irrelevant results.

**F. Scope**

The feature will use:

- A curated bilingual dictionary
- Rule-based normalization
- Subject and grade recognition
- Controlled query expansion

It will not use:

- Multilingual embeddings
- Vector databases
- Neural semantic search
- Large language models for query interpretation

### 6.6 Query Processing and Retrieval Workflow

The complete search process will follow this workflow:

```mermaid
flowchart TD
    A["User Query"] --> B["Query Normalization"]
    B --> C["Tokenization"]
    C --> D["Subject and Grade Recognition"]
    D --> E["Khmer-English Query Expansion"]
    E --> F["Inverted Index Lookup"]
    F --> G["Candidate Documents"]
    G --> H["Ranking: TF-IDF / BM25"]
    H --> I["Metadata Filtering"]
    I --> J["Ranked Results"]
    J --> K["Retrieve Book Information"]
    K --> L["Display Results"]
```

Candidate documents are retrieved from the inverted index and then ranked using either TF-IDF or BM25 during experimentation. The ranking algorithm used for an experiment is selectable at the engine level, but the final website will expose a single default ranking algorithm chosen from the evaluation results.

The original query and expanded terms should remain available for debugging and evaluating the effect of query expansion.

## 7. System Architecture

The system will use a simple architecture with three main parts:

1. **Data Pipeline:** Collects, cleans, preprocesses, and indexes book metadata.
2. **Backend and IR Engine:** Handles query processing, retrieval, ranking, and database access.
3. **Frontend:** Provides a simple interface for searching and accessing books.

### 7.1 Overall Architecture

```mermaid
flowchart TD
    A["Sala Digital GraphQL API"] --> B["Data Pipeline"]
    B --> C[("SQLite Database")]
    B --> D["Inverted Index"]

    U["User"] --> F["Frontend"]
    F --> G["FastAPI Backend"]

    G --> H["IR Engine"]
    H --> D
    H --> C

    G --> F
    F --> R["Search Results"]
    R --> P["View / Download PDF"]
```

### 7.2 Main Components

**Frontend**

- Search input
- Search results
- Book information
- Metadata filters
- PDF viewing and downloading links

**FastAPI Backend**

- Search API
- Request handling
- Metadata filtering
- Communication between frontend and IR engine

**IR Engine**

- Query preprocessing
- Khmer–English query expansion
- Inverted index lookup
- Candidate retrieval
- TF-IDF and cosine similarity
- BM25 ranking
- A ranking selector used for experiments

Both TF-IDF and BM25 operate on the same inverted index and document collection and are treated as experimental alternatives rather than simultaneous production ranking methods. After evaluation, one algorithm is selected as the default for the final application.

**Database and Index**

- SQLite stores book records and structured metadata.
- The inverted index stores term-to-document mappings and retrieval statistics.

The IR engine should be implemented independently of the web framework so that it can be tested without running the website.

### 7.3 Development and Production Strategy

During development, both algorithms will be implemented:

- TF-IDF with cosine similarity
- BM25
- Both using the same inverted index, document collection, and evaluation dataset

For the final application, one default ranking algorithm will be selected based on the evaluation results. BM25 is the preferred candidate, but it must be justified by testing.

The final website does not need an algorithm selector. The comparison belongs in the experiments and report, not necessarily in the user interface.

## 8. Technology Stack

| Component                 | Technology                                  |
| ------------------------- | ------------------------------------------- |
| Programming Language      | Python                                      |
| Data Collection           | Requests / HTTP Client                      |
| API Source                | Sala Digital GraphQL                        |
| Data Processing           | Python                                      |
| NLP Preprocessing         | Khmer and English tokenization tools        |
| Bilingual Query Expansion | Python dictionary and rule-based processing |
| Database                  | SQLite                                      |
| Inverted Index            | Custom Python implementation                |
| Retrieval Algorithms      | Custom Python implementation                |
| Backend                   | FastAPI                                     |
| Frontend                  | Jinja2, HTML, CSS, Bootstrap                |
| Version Control           | Git and GitHub                              |

The project will implement its core retrieval logic rather than relying on Elasticsearch or another external search engine.

## 9. Project Scope and Limitations

### Included in Scope

- Educational book metadata collection from Sala Digital.
- Automated data fetching, cleaning, and preprocessing.
- Khmer and English text processing.
- Vocabulary and inverted index construction.
- TF-IDF with cosine similarity as the baseline ranking algorithm.
- BM25 as the primary candidate ranking algorithm.
- Comparison of TF-IDF and BM25 on the same dataset.
- Field-based ranking.
- Dictionary-based Khmer–English query expansion.
- Subject and grade normalization.
- Metadata filtering.
- Search result ranking and evaluation.
- Simple website for searching, viewing, and downloading books.

### Excluded from Scope

- Full-text PDF content indexing and retrieval.
- OCR processing of scanned books.
- Semantic search using multilingual embeddings.
- Neural or deep-learning-based retrieval models.
- Large-scale distributed search infrastructure.
- Elasticsearch or other external search engines.
- Complex frontend features or advanced user management.

### Limitations

1. **Metadata Dependency:** Search quality depends on the completeness and accuracy of metadata provided by Sala Digital.
2. **No PDF Full-Text Search:** The initial system searches metadata only.
3. **Bilingual Dictionary Coverage:** Cross-language retrieval depends on the quality and coverage of the curated dictionary.
4. **Khmer Tokenization:** Word segmentation may affect retrieval quality when text contains inconsistent spacing or formatting.
5. **API Availability:** Data collection depends on the availability and stability of the Sala Digital API.
6. **Evaluation Dataset:** Evaluation quality depends on the diversity of queries and consistency of relevance judgments.
