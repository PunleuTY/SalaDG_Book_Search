# Sala Digital Book Search Engine

## Team Task Breakdown & Implementation Plan

**Duration:** 4 Weeks (17 November – 14 December 2026)  
**Team size:** 5 Members  
**Project:** Information Retrieval — Sala Digital Book Search Engine  
**Dataset:** Approximately 6,000 books from MoEyS Sala Digital

---

# 1. Project Architecture

## 1.1 Technology Stack

| Component         | Technology                     | Responsibility                                      |
| ----------------- | ------------------------------ | --------------------------------------------------- |
| Frontend          | React.js                       | Search interface, filters, results, suggestions     |
| Backend           | Python + FastAPI               | REST API, request handling, integration             |
| Database          | SQLite                         | Book metadata and persistent records                |
| IR Engine         | Python                         | Query processing, indexing, ranking                 |
| NLP               | Khmer text processing tools    | Unicode normalization, word segmentation, stopwords |
| Data Collection   | Python + GraphQL               | Fetch and clean book metadata                       |
| Testing           | Pytest + React Testing Library | Backend, IR, and frontend testing                   |
| API Documentation | FastAPI / Swagger              | API documentation                                   |
| Version Control   | Git + GitHub                   | Collaboration and code management                   |
| Deployment        | Docker                         | Application packaging and deployment                |

**Architecture decisions:**

- Build our own Information Retrieval engine instead of relying on Elasticsearch.
- Store book metadata in SQLite.
- Build the inverted index separately and load it into memory when the backend starts.
- Perform preprocessing and indexing offline instead of processing all books on every search request.
- Keep the IR engine independent from FastAPI so it can be tested independently.

## 1.2 System Architecture Diagram

```mermaid
flowchart TB
    subgraph DATA["Data Collection Pipeline"]
        A["Sala Digital GraphQL API"]
        B["Fetch Book Metadata"]
        C["Data Cleaning & Validation"]
        D["Cleaned Book Dataset"]
        A --> B --> C --> D
    end

    subgraph STORAGE["Data Storage"]
        E[("SQLite Database")]
        F["Inverted Index Artifact"]
        D --> E
    end

    subgraph INDEX["Offline Indexing Pipeline"]
        G["Khmer Text Preprocessing"]
        H["Tokenization & Segmentation"]
        I["Build Inverted Index"]
        D --> G --> H --> I --> F
    end

    subgraph APP["Search Application"]
        J["React.js Frontend"]
        K["FastAPI Backend"]
        L["Query Processing"]
        M["Custom IR Engine"]
        N["TF-IDF / BM25"]
        O["Retrieve Book Metadata"]

        J <-->|"HTTP / JSON"| K
        K --> L
        L --> M
        F --> M
        M --> N
        N --> O
        E --> O
        O --> K
    end

    P["Ranked Search Results"]
    K --> P
    P --> J
```

## 1.3 Search Request Flow

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend
    participant API as FastAPI
    participant IR as IR Engine
    participant DB as SQLite

    User->>UI: Enter search query
    UI->>API: Send query + filters + method
    API->>IR: Process search request
    IR->>IR: Normalize and tokenize query
    IR->>IR: Retrieve candidates from index
    IR->>IR: Rank using selected algorithm
    IR->>DB: Retrieve book metadata
    DB-->>IR: Return book records
    IR-->>API: Ranked results
    API-->>UI: JSON response
    UI-->>User: Display search results
```
