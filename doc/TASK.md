# Individual Responsibilities & Subtasks

| #   | Task / Responsibility           | Assignee           |
| --- | ------------------------------- | ------------------ |
| 1   | Data Collection & Cleaning      | Song Kimleangchhay |
| 2   | NLP Preprocessing & Indexing    | Srey Sitharath     |
| 3   | Ranking Algorithms & Evaluation | Ty Punleu          |
| 4   | Backend Engineering & Database  | Sam Sotheara       |
| 5   | Frontend Development            | Phon Seaklang      |

## Person 1 - Data Collection & Cleaning

**Owner:** Song Kimleangchhay

**Objective:** Collect approximately 6,000 books from Sala Digital and prepare a reliable, clean dataset for the search engine.

### Tasks

**A. Data Collection**

- Investigate the Sala Digital GraphQL API.
- Implement book metadata extraction using the `getAllBooks` operation.
- Fetch all available book records.
- Collect relevant metadata:
  - Book ID
  - Title
  - Grade / Education level
  - Category / Subject
  - View count
  - Download count
  - Source URL
  - Download URL
- Implement pagination or batch handling if necessary.
- Handle request failures and retry unsuccessful requests.
- Save raw records before performing cleaning.

**B. Data Cleaning & Validation**

- Identify and remove duplicate records.
- Detect empty or invalid records.
- Validate required metadata fields.
- Identify missing grade and category information.
- Check broken source and download links.
- Investigate and implement broken-link recovery where possible.
- Handle unavailable or inaccessible book links.
- Validate recovered links.
- Record unresolved issues instead of silently discarding records.

**C. Dataset Preparation**

- Export the cleaned dataset as JSON.
- Ensure consistent field names and data types.
- Provide a data quality report.
- Document the collection and cleaning methodology.
- Provide the final dataset to the backend and indexing developers.

### Deliverables

1. Raw dataset (`raw_books.json`).
2. Cleaned dataset (`cleaned_books.json`).
3. Data quality report.
4. Data collection and cleaning scripts.
5. Documentation of missing records and broken-link recovery.

---

## Person 2 — NLP Preprocessing & Indexing

**Owner:** Srey Sitharath

**Objective:** Develop the Khmer text preprocessing pipeline and custom inverted index to support efficient information retrieval.

### Tasks

**A. Khmer Text Preprocessing**

- Investigate Khmer Unicode normalization.
- Implement Khmer Unicode normalization.
- Research and implement Khmer word segmentation.
- Handle punctuation, whitespace, and unnecessary characters.
- Identify and implement Khmer stopword removal.
- Preserve meaningful terms and book metadata.
- Test preprocessing against different Khmer text samples.

**B. Document Processing**

- Load the cleaned book dataset.
- Extract searchable text fields, primarily book titles and relevant metadata.
- Apply the preprocessing pipeline to each document.
- Generate processed tokens for each book.
- Store processed documents in a consistent format.

**C. Inverted Index Construction**

- Design the inverted index data structure.
- Map each term to the documents containing it.
- Store term frequency and document frequency.
- Store positional information if required for phrase or proximity search.
- Implement index construction.
- Implement index persistence and loading.
- Optimize the index for efficient retrieval.

**D. Integration**

- Provide reusable preprocessing functions.
- Provide index loading and retrieval interfaces.
- Work with Person 3 to integrate the index with ranking algorithms.
- Work with Person 4 to expose the index through the backend.

### Deliverables

1. Khmer preprocessing module.
2. Tokenization and segmentation module.
3. Processed document dataset.
4. Inverted index.
5. Boolean retrieval implementation.
6. Technical documentation and tests.

---

## Person 3 — Ranking Algorithms & Evaluation

**Owner:** Ty Punleu

**Objective:** Implement classical retrieval and ranking algorithms and evaluate their effectiveness using human relevance judgments.

### Tasks

**A. Retrieval Algorithms**

- Understand and implement TF-IDF weighting.
- Implement cosine similarity.
- Implement BM25 ranking.
- Integrate the ranking algorithms with the inverted index from Person 2.
- Ensure the algorithms return ranked document IDs and relevance scores.
- Support selecting the ranking method.
- Test all methods using sample documents and queries.

**B. Search Evaluation Dataset** (Can ask all members to help on human judgement)

- Prepare approximately 50 Khmer search queries.
- Include different query categories:
  - Subject-based queries.
  - Subject + grade queries.
  - Book title keywords.
  - Topic-based queries.
  - Vocabulary-mismatch queries.
- Collect the top 10–20 results from each retrieval method.
- Create a pooled candidate set.
- Prepare human relevance judgments.
- Use two independent annotators per query.
- Apply a graded relevance scale:
  - 0: Not relevant.
  - 1: Partially relevant.
  - 2: Highly relevant.
- Resolve disagreements through discussion.

**C. Evaluation Metrics**

- Implement Precision@k.
- Implement Recall@k.
- Implement F1-score.
- Implement Mean Average Precision (MAP).
- Implement Normalized Discounted Cumulative Gain (NDCG).
- Compare Boolean, TF-IDF, and BM25 using the same test queries and relevance judgments.
- Analyze incorrect and weak search results.
- Investigate the impact of Khmer segmentation and vocabulary mismatch.

**D. Optional Advanced Retrieval**

- Investigate query expansion using synonyms and alternative vocabulary.
- Explore embeddings for semantic retrieval if time permits.
- Compare lexical and semantic retrieval if implemented.

### Deliverables

1. TF-IDF implementation.
2. Cosine similarity implementation.
3. BM25 implementation.
4. Search test query dataset.
5. Human relevance judgment dataset.
6. Evaluation scripts and metrics.
7. Ranking comparison report and visualizations.

---

## Person 4 — Backend Engineering & Database

**Owner:** Sam Sotheara

**Objective:** Develop the backend API, database integration, and connect the frontend with the custom Information Retrieval engine.

### Tasks

**A. Backend Setup**

- Set up the FastAPI project.
- Organize the backend project structure.
- Configure environment variables.
- Implement application startup and shutdown.
- Configure CORS for frontend communication.
- Set up API documentation through Swagger.

**B. SQLite Database**

- Design the book database schema.
- Create the books table.
- Define appropriate data types and constraints.
- Add database indexes for frequently filtered metadata.
- Implement database connection and session management.
- Implement functions to import cleaned book records.
- Test database queries and data consistency.

**C. Search API**

- Implement `GET /api/search`.
- Accept search query parameters.
- Support ranking method selection.
- Support grade filtering.
- Support pagination and top-k results.
- Return ranked book records and relevance scores.
- Implement request validation and error handling.

**D. Additional APIs**

- Implement `GET /api/books/{id}` for book details.
- Implement `GET /api/suggestions` for book suggestions.
- Implement `GET /api/grades` for available grade filters.
- Implement `GET /api/health` for application health checks.

**E. Search Engine Integration**

- Integrate the preprocessing and indexing module.
- Integrate Boolean, TF-IDF, and BM25 retrieval.
- Load the inverted index during application startup.
- Connect the retrieval engine to SQLite metadata.
- Ensure filtering and ranking work together.
- Test the complete search request flow.

**F. Reliability & Performance**

- Add structured logging.
- Handle invalid requests and internal errors.
- Test API response times.
- Avoid rebuilding the index for every request.
- Test concurrent search requests.

### Deliverables

1. FastAPI backend.
2. SQLite database schema.
3. Search and supporting API endpoints.
4. Integrated IR engine.
5. API documentation.
6. Backend tests.

---

## Person 5 — Frontend Development

**Owner:** Phon Seaklang

**Objective:** Build a user-friendly React application that allows students and teachers to search and discover books efficiently.

### Tasks

**A. Frontend Setup**

- Initialize React.js project.
- Set up the project structure.
- Choose and configure the UI component library or styling approach.
- Design a consistent layout and responsive interface.
- Create reusable UI components.

**B. Search Interface**

- Build the main search page.
- Implement the search input.
- Implement search submission.
- Display loading states.
- Display empty search results.
- Display error messages.
- Display ranked book results.

**C. Search Controls**

- Implement grade-level filtering.
- Implement retrieval method selection:
  - Boolean.
  - TF-IDF.
  - BM25.
- Implement top-k selection if supported.
- Support clearing filters and resetting searches.

**D. Search Result Display**

- Display book titles.
- Display grade and category.
- Display view and download counts where available.
- Display relevance scores where appropriate.
- Provide direct source links.
- Provide download links when available.
- Implement pagination.

**E. Book Suggestions**

- Create a book suggestion section.
- Display related or recommended books.
- Integrate keyword and category-based suggestions.
- Display popularity-based recommendations using view and download counts.

**F. API Integration**

- Connect React to the FastAPI backend.
- Integrate search endpoints.
- Integrate grade filters.
- Integrate retrieval method selection.
- Integrate book suggestion endpoints.
- Test frontend and backend communication.

### Deliverables

1. React frontend application.
2. Search interface.
3. Grade filter and ranking selector.
4. Search result components.
5. Book suggestion section.
6. Responsive and integrated user interface.

---

# 4. Four-Week Implementation Timeline

## Week 1 — Foundation & Initial Development

**17 November – 23 November**

| Person   | Tasks                                                                                            | Expected Deliverable                   |
| -------- | ------------------------------------------------------------------------------------------------ | -------------------------------------- |
| Person 1 | Investigate GraphQL API, implement book extraction, save raw records, define cleaning rules      | Initial raw dataset                    |
| Person 2 | Research Khmer normalization, segmentation, stopwords; design preprocessing and index structures | Preprocessing prototype                |
| Person 3 | Research Boolean, TF-IDF, BM25; define evaluation methodology; prepare sample queries            | Ranking design and initial experiments |
| Person 4 | Set up FastAPI, design SQLite schema, define API contracts                                       | Backend skeleton and database schema   |
| Person 5 | Initialize React, design search page, create search and result components using mock data        | Frontend prototype                     |

**Milestone:** All five modules have started, and their interfaces are agreed upon.

## Week 2 — Core Implementation

**24 November – 30 November**

| Person   | Tasks                                                                                                                  | Expected Deliverable            |
| -------- | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Person 1 | Complete metadata collection, deduplicate, validate records, recover broken links, export cleaned dataset              | Cleaned dataset                 |
| Person 2 | Implement Khmer normalization, segmentation, stopword removal, document processing, inverted index, Boolean operations | Working preprocessing and index |
| Person 3 | Implement Boolean retrieval integration, TF-IDF, cosine similarity, BM25 using sample data                             | Working ranking algorithms      |
| Person 4 | Implement database import, search API structure, grade filter, and backend integration interfaces                      | Functional backend API          |
| Person 5 | Complete search UI, result display, grade filter, ranking selector, and API connection preparation                     | Functional frontend             |

**Milestone:** Core modules are implemented and ready for integration.

## Week 3 — Integration & Advanced Features

**1 December – 7 December**

| Person   | Tasks                                                                                                       | Expected Deliverable       |
| -------- | ----------------------------------------------------------------------------------------------------------- | -------------------------- |
| Person 1 | Final data quality audit, resolve remaining issues, document collection and cleaning                        | Final corpus               |
| Person 2 | Build the final inverted index, optimize retrieval, test Khmer queries, integrate with backend              | Integrated indexing module |
| Person 3 | Prepare 50 test queries, create relevance judgments, run ranking comparisons, calculate evaluation metrics  | Initial evaluation results |
| Person 4 | Complete API integration, connect IR engine to SQLite, implement suggestions and pagination                 | Integrated backend         |
| Person 5 | Connect actual backend, implement suggestions, handle loading/error states, test complete search experience | Integrated frontend        |

**Milestone:** A complete end-to-end search application is available.

## Week 4 — Testing, Evaluation & Finalization

**8 December – 14 December**

| Person   | Tasks                                                                                              | Expected Deliverable                    |
| -------- | -------------------------------------------------------------------------------------------------- | --------------------------------------- |
| Person 1 | Final corpus verification, data quality documentation, resolve remaining data issues               | Final dataset and documentation         |
| Person 2 | Test Khmer preprocessing and indexing, fix retrieval issues, document methodology                  | Final preprocessing and indexing module |
| Person 3 | Complete evaluation, analyze results, compare algorithms, prepare result tables and visualizations | Final evaluation report                 |
| Person 4 | Backend testing, performance testing, error handling, deployment configuration, API documentation  | Stable backend                          |
| Person 5 | End-to-end testing, UI fixes, responsive design, final application demo                            | Final frontend                          |

**All Members:**

- Review the complete system.
- Verify all mandatory project requirements.
- Prepare technical documentation.
- Prepare presentation slides.
- Prepare the final demonstration.
- Ensure every member understands the overall system.

**Milestone:** Final working application, evaluation report, documentation, and presentation.

---

# 5. Task Dependencies & Parallel Execution

The team should work in parallel, with dependencies only where necessary.

```mermaid
flowchart TD
    A["Person 1: Data Collection & Cleaning"]
    B["Person 2: Preprocessing & Indexing"]
    C["Person 3: Ranking & Evaluation"]
    D["Person 4: Backend & Database"]
    E["Person 5: Frontend"]

    A -->|"Cleaned dataset"| B
    A -->|"Book records"| D
    B -->|"Inverted index"| C
    B -->|"Preprocessing and index interface"| D
    C -->|"Ranking functions"| D
    D -->|"REST API"| E

    F["Sample data / mock results"]
    F -.-> B
    F -.-> C
    F -.-> E

    G["Final Integration & Testing"]
    D --> G
    E --> G
    C --> G
    B --> G
    A --> G
```

### Important Collaboration Rules

1. Person 1 should provide an initial sample dataset during Week 1. Person 2 and Person 4 should not wait for the complete dataset.
2. Person 2 and Person 3 should agree on the inverted index interface before implementing their integration.
3. Person 3 should implement ranking algorithms using sample documents while waiting for the complete index.
4. Person 4 should define the API contract early so Person 5 can develop against mock responses.
5. Person 5 should not wait for the backend to be completed before developing the frontend.
6. Start integrating modules during Week 2, not only during Week 4.
7. Each person should test their own module before merging changes into the main branch.
