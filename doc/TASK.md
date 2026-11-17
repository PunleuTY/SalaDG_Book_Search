# Team Responsibilities and Task Assignment

## Khmer Educational Book Information Retrieval System

## 1. Team Overview

The project is divided into five main responsibilities. Each member owns a major component of the system, with specific tasks and deliverables.

| No. | Assigned Member    | Main Responsibility              | Primary Focus                                                                             |
| --- | ------------------ | -------------------------------- | ----------------------------------------------------------------------------------------- |
| 1   | Song Kimleangchhay | Data Collection & Cleaning       | Fetching, cleaning, transforming, and storing book metadata                               |
| 2   | Srey Sitharath     | NLP Preprocessing & Indexing     | Khmer and English preprocessing, vocabulary, inverted index, and term/document statistics |
| 3   | Ty Punleu          | Ranking Algorithms & Retrieval   | TF-IDF, cosine similarity, BM25, field-aware scoring, and comparative experiments         |
| 4   | Sam Sotheara       | IR Evaluation & Search Analysis  | Evaluation queries, relevance judgments, metrics, and TF-IDF/BM25 comparison              |
| 5   | Phon Seaklang      | Search Application & Integration | Simple website, backend integration, search interface, and book access                    |

Each member is responsible for implementing and documenting their assigned component. However, the project is a shared learning exercise, so all members are expected to understand how the complete Information Retrieval system works.

---

## 2. Individual Responsibilities and Tasks

### 1. Song Kimleangchhay — Data Collection & Cleaning

**Main responsibility:** Build the data collection and preparation pipeline that retrieves book metadata from Sala Digital and prepares reliable records for the Information Retrieval system.

#### Subtasks

**1.1. Data Collection**

- Explore and understand the Sala Digital GraphQL API.
- Implement data fetching using the `getAllBooks` operation.
- Handle pagination to retrieve all available book records.
- Handle API errors, timeouts, and incomplete responses.
- Preserve the original API responses as raw data.
- Ensure the collection process can be repeated.

**1.2. Data Cleaning**

- Remove duplicate book records using the book ID.
- Handle missing and null values.
- Validate required fields such as book ID and title.
- Validate PDF and thumbnail URLs where appropriate.
- Identify invalid or incomplete records.
- Standardize inconsistent metadata formats.
- Preserve valid records when individual records fail validation.

**1.3. Data Transformation**

- Convert API responses into a consistent document structure.
- Extract searchable fields:
  - Title
  - Author
  - Prepared by
  - Category
  - Subcategories
  - Tags
  - Taxonomies
  - Organization
- Extract structured metadata:
  - Language
  - Publication year
  - Number of pages
  - File size
  - Views and downloads
  - PDF URL
  - Thumbnail URL
  - Creation and update timestamps
- Keep searchable text fields distinguishable for field-based retrieval.

**1.4. Database Storage**

- Design the initial book metadata table in SQLite.
- Store cleaned and transformed records.
- Use the original book ID as the unique identifier.
- Support inserting new records and updating modified records.
- Avoid deleting previously valid data when a collection run fails.

**1.5. Pipeline Automation**

- Organize the pipeline into reusable modules.
- Implement a main pipeline entry point:

```bash
python -m pipeline.run
```

- Support incremental updates where possible.
- Track new, updated, unchanged, and invalid records.
- Generate a pipeline execution report.

#### Deliverables

1. GraphQL data collection module.
2. Raw collected dataset.
3. Data cleaning and transformation modules.
4. SQLite book metadata storage.
5. Automated pipeline entry point.
6. Data quality and pipeline execution report.
7. Documentation explaining the source, fields, cleaning rules, and pipeline process.

**Expected handover:** A reliable and structured book dataset in SQLite, ready for NLP preprocessing and indexing.

---

### 2. Srey Sitharath — NLP Preprocessing & Indexing

**Main responsibility:** Prepare Khmer and English text for retrieval and implement the vocabulary and inverted index that form the foundation of the Information Retrieval engine.

#### Subtasks

**2.1. Khmer and English Text Preprocessing**

- Understand the searchable fields provided by the data collection component.
- Implement Khmer Unicode normalization.
- Handle Khmer whitespace and punctuation variations.
- Implement Khmer word segmentation.
- Implement English lowercasing and tokenization.
- Handle English punctuation.
- Apply appropriate stopword removal.
- Explore optional English stemming or lemmatization.
- Ensure preprocessing is consistent for both documents and queries.

**2.2. Vocabulary Construction**

- Extract unique terms from processed documents.
- Assign a unique integer term ID to each vocabulary term.
- Calculate term frequency and document frequency.
- Track vocabulary statistics.
- Handle duplicate terms and empty documents appropriately.

**2.3. Inverted Index Construction**

- Implement an inverted index mapping terms to document IDs.
- Store term frequency for each document.
- Store document frequency and document-length statistics, including per-field lengths.
- Preserve field information so ranking algorithms can distinguish title, category, tags, and other fields.
- Support efficient lookup of documents containing a term.
- Store the index persistently or provide a reliable way to load it from storage.

Example:

```text
mathematics
    -> Document 101
    -> Document 205
    -> Document 310

science
    -> Document 150
    -> Document 220
```

**2.4. Index Integration**

- Coordinate with Song to receive processed book records.
- Coordinate with Ty to provide the index interface and statistics required for ranking.
- Make sure the index can be rebuilt when the underlying dataset changes.
- Provide clear methods for other modules to access the index.

#### Deliverables

1. Khmer and English preprocessing module.
2. Tokenization and normalization implementation.
3. Vocabulary construction module.
4. Inverted index implementation.
5. Term frequency, document frequency, and document-length statistics.
6. Tests and documentation for preprocessing and indexing.

**Expected handover:** A working inverted index and preprocessing interface that the ranking algorithms can use directly.

---

### 3. Ty Punleu — Ranking Algorithms & Retrieval

**Main responsibility:** Implement the two ranked retrieval algorithms under investigation — TF-IDF with cosine similarity as the baseline and BM25 as the primary candidate — and integrate them with the inverted index and query processing workflow. Both algorithms operate on the same index and document collection so they can be compared directly.

#### Subtasks

**3.1. Query Processing Integration**

- Receive the original user query.
- Apply the same text preprocessing rules used during indexing.
- Coordinate with Srey to use the correct tokenizer and normalization methods.
- Integrate the bilingual query expansion module.
- Preserve the original query and expanded terms for analysis.
- Prepare processed query terms for retrieval.

**3.2. TF-IDF Implementation (Baseline)**

- Implement term frequency calculation.
- Implement inverse document frequency calculation.
- Calculate TF-IDF document vectors.
- Calculate query vectors.
- Handle document length and term statistics.
- Support field-based weighting where appropriate.
- Treat TF-IDF with cosine similarity as the baseline for comparison with BM25.

**3.3. Cosine Similarity**

- Implement cosine similarity between query and document vectors.
- Calculate similarity scores for candidate documents.
- Sort documents by their relevance scores.
- Return the top-ranked document IDs and scores.

**3.4. BM25 Implementation (Primary Candidate)**

- Implement BM25 scoring.
- Calculate document frequency and inverse document frequency.
- Calculate document length from the processed searchable metadata fields, not from the original PDF content.
- Calculate average document length.
- Apply document length normalization, noting that indexed documents are short metadata records.
- Support BM25 parameters such as `k1` and `b`.
- Experiment with `k1` and `b` values and examine the effect of length normalization on short metadata documents.
- Apply field-aware scoring so that title and category matches contribute more strongly.
- Integrate bilingual query expansion with BM25.
- Compare BM25 results with TF-IDF using the same queries and evaluation dataset.

**3.5. Field-Based Ranking**

Explore assigning different weights to searchable fields.

For example:

- Title: High weight
- Category and subcategories: High weight
- Tags: Medium weight
- Author and prepared by: Medium weight
- Organization: Lower weight

The weights should be configurable and evaluated rather than selected arbitrarily.

**3.6. Bilingual Query Expansion Integration**

Work with the bilingual dictionary and query normalization rules to support cross-language retrieval.

For example:

```text
Original query:
គណិតវិទ្យាទី១២

Expanded concepts:
Subject:
    គណិតវិទ្យា
    mathematics
    math

Grade:
    ទី១២
    ថ្នាក់ទី១២
    Grade 12
```

- Integrate expanded terms into the retrieval process.
- Avoid treating every expanded term as equally important.
- Prevent excessive expansion that could introduce irrelevant results.
- Allow the system to run with and without query expansion for comparison.
- Ensure query expansion works with both TF-IDF and BM25 where appropriate.

**3.7. Retrieval Integration**

- Coordinate with Srey to access the inverted index.
- Coordinate with Phon to expose a clean search interface to the backend.
- Return ranked document IDs and relevance scores.
- Ensure the final results preserve ranking order.
- Support metadata filters without losing relevant candidates.

#### Deliverables

1. TF-IDF (baseline) and cosine similarity implementations.
2. BM25 (primary candidate) implementation with metadata-based document length.
3. Field-aware ranking support.
4. Query processing and bilingual expansion integration for both algorithms.
5. Search and ranking interface returning ranked document IDs and relevance scores.
6. TF-IDF versus BM25 comparison experiments using the same evaluation dataset.
7. Tests and documentation explaining ranking calculations.

**Expected handover:** A reusable IR retrieval engine that accepts queries and returns ranked book document IDs and relevance scores.

---

### 4. Sam Sotheara — IR Evaluation & Search Analysis

**Main responsibility:** Design the evaluation methodology, prepare the search query dataset, coordinate human relevance judgments, calculate IR metrics, and analyze the effectiveness of different retrieval approaches.

This role is important because the project should demonstrate not only that the system works, but also how well it retrieves relevant educational books.

#### Subtasks

**4.1. Evaluation Query Dataset**

Prepare approximately 50 representative search queries.

The dataset should cover different languages, search patterns, and educational topics.

The query set should include:

- Khmer-only queries.
- English-only queries.
- Cross-language queries.
- Subject-based queries.
- Grade-based queries.
- Combined subject and grade queries.
- Short and multi-term queries.
- Queries with common spelling, spacing, or numeral variations.

**4.2. Human Relevance Judgments**

Coordinate the creation of relevance judgments for the evaluation dataset.

For each query, collect a set of candidate documents and assign relevance labels.

Use the following scale:

| Label | Meaning            | Description                                                                     |
| ----- | ------------------ | ------------------------------------------------------------------------------- |
| 0     | Not Relevant       | The book does not match the query's intended subject, grade, or topic           |
| 1     | Partially Relevant | The book is related to the query but does not fully satisfy the intended search |
| 2     | Highly Relevant    | The book clearly matches the intended subject, grade, or topic                  |

Judgments should consider the book's title, category, subcategories, tags, and other available metadata.

**4.3. Evaluation Dataset Coverage Criteria**

The evaluation dataset should represent the types of queries the system claims to support.

Recommended coverage:

| Query Category                  | Suggested Number | Example                |
| ------------------------------- | ---------------: | ---------------------- |
| Khmer-only                      |               10 | គណិតវិទ្យា             |
| English-only                    |               10 | Mathematics            |
| Khmer-to-English cross-language |               10 | គណិតវិទ្យាទី១២         |
| English-to-Khmer cross-language |                5 | Grade 12 Physics       |
| Subject and grade combinations  |               10 | វិទ្យាសាស្ត្រថ្នាក់ទី៩ |
| Variations and edge cases       |                5 | គណិតវិទ្យា 12          |

These are suggested proportions for an initial 50-query dataset. The categories can overlap, but the final dataset should contain enough examples to evaluate each important capability.

The dataset should also cover:

- Different subjects such as Mathematics, Science, Physics, Chemistry, and Biology.
- Different education levels and grades available in the corpus.
- Khmer and English metadata.
- Queries with both subject and grade constraints.
- Queries where the subject or grade appears in different metadata fields.
- Queries with inconsistent spacing or Khmer/Arabic numeral variations.
- Queries that should return few or no relevant results.

Do not create queries that the collected dataset cannot reasonably support. First inspect the available metadata and then prepare realistic queries.

**4.4. Relevance Judgment Process**

For every query:

1. Record the original query and its intended meaning.
2. Identify the expected subject, grade, or topic when applicable.
3. Collect candidate books from the corpus.
4. Review each candidate's available metadata.
5. Assign a relevance score of 0, 1, or 2.
6. Record the reason for the judgment when necessary.
7. Resolve unclear or inconsistent judgments through discussion.

Use a consistent evaluation dataset so that all retrieval algorithms are compared against the same judgments.

**Important team collaboration note:** Sam is the primary owner responsible for designing the evaluation dataset, organizing human relevance judgments, maintaining the judgment records, and ensuring consistency. However, human judgment is not a task that should be completed by Sam alone. Sam should divide the query and document judgment workload among all five members. Each member should help review and judge relevant search results, while Sam coordinates the process and consolidates the final dataset.

**4.5. Evaluation Metrics**

Implement and calculate:

- Precision@K
- Recall@K
- F1-score
- Mean Average Precision (MAP)
- Normalized Discounted Cumulative Gain (NDCG)

Use the relevance labels consistently. For metrics that require binary relevance, define and document the threshold used, such as treating label 2 as relevant or treating labels 1 and 2 as relevant.

For graded ranking evaluation, use the 0–2 relevance scale with an appropriate gain function for NDCG.

**4.6. Algorithm Comparison**

Evaluate and compare TF-IDF with cosine similarity and BM25 using identical queries and relevance judgments on the same document collection.

Analyze:

- Which algorithm retrieves more relevant books.
- Which algorithm produces better rankings.
- How ranking changes for different query types, separately for Khmer, English, and cross-language queries.
- How field weighting affects results.
- Whether BM25 length normalization makes a meaningful difference for short metadata documents.
- Which algorithm performs better overall and why, and recommend the default algorithm for the final application.

**4.7. Bilingual Query Expansion Evaluation**

Compare two configurations using the same evaluation queries and relevance judgments.

**Baseline:**

- Original query only.
- No bilingual query expansion.

**Proposed approach:**

- Query normalization.
- Khmer–English dictionary expansion.
- Subject and grade normalization.

Compare their performance separately for Khmer, English, and cross-language queries, and run the comparison for both TF-IDF and BM25.

The analysis should explain whether query expansion improves retrieval, has little effect, or introduces irrelevant results.

**4.8. Result Analysis and Reporting**

- Prepare metric comparison tables.
- Visualize relevant evaluation results where useful.
- Identify successful and unsuccessful queries.
- Analyze common retrieval errors.
- Discuss limitations of the dataset and evaluation process.
- Summarize findings and suggest improvements.

#### Deliverables

1. Evaluation query dataset.
2. Query category and coverage documentation.
3. Human relevance judgment dataset.
4. Evaluation metric implementation.
5. Algorithm comparison results.
6. Bilingual query expansion comparison.
7. Evaluation report with analysis and findings.

**Expected handover:** A reproducible evaluation dataset and report that demonstrate the effectiveness and limitations of the implemented IR system.

---

### 5. Phon Seaklang — Search Application & Integration

**Main responsibility:** Build a simple website that allows users to search educational books and access their metadata and original PDF files. Integrate the frontend with the backend and IR engine.

The focus should be on usability and integration rather than developing a complex frontend application.

#### Subtasks

**5.1. Frontend Development**

Build a simple interface that includes:

- Search input.
- Search button.
- Search results list.
- Book title and thumbnail.
- Author and publication information.
- Category and subject information.
- Relevant metadata.
- PDF viewing and downloading links.

**5.2. Search Result Presentation**

- Display ranked results returned by the IR engine.
- Preserve the relevance ranking order.
- Display useful book information.
- Show an appropriate message when no results are found.
- Support pagination if necessary.

**5.3. Search Filters**

Implement simple metadata filters where useful:

- Language
- Subject or category
- Publication year
- Grade or education level, if available in the collected metadata

Filters should work with the retrieval backend rather than independently searching the database.

**5.4. Backend Integration**

- Implement or integrate FastAPI endpoints.
- Connect the search interface to the IR engine.
- Send user queries to the backend.
- Receive ranked document IDs and scores.
- Retrieve corresponding book metadata from SQLite.
- Return results in the correct ranking order.
- Handle invalid queries and application errors.

**5.5. Book Access**

- Provide links to original PDF files.
- Support opening or downloading PDFs when the source permits.
- Display book details before accessing the PDF.
- Handle missing or unavailable PDF links gracefully.

**5.6. System Integration and Testing**

- Coordinate with Song for database structure.
- Coordinate with Srey for index interfaces.
- Coordinate with Ty for the retrieval interface.
- Coordinate with Sam for evaluation and query testing.
- Test the complete search workflow.

#### Deliverables

1. Simple search website.
2. Search and book detail interface.
3. FastAPI integration.
4. Search API endpoint.
5. Metadata filtering.
6. PDF viewing and downloading links.
7. Integration and application testing.
8. Basic setup and usage documentation.

**Expected handover:** A functional website connected to the IR engine that allows users to search, view, and access educational books.

---

## 3. Shared Responsibilities for All Members

Although each member has a primary responsibility, everyone should participate in the complete Information Retrieval process.

The purpose of this project is to learn how an IR system works, not simply to complete five independent programming tasks.

### 3.1. Understand the Complete IR Pipeline

Every member should understand the overall workflow:

```text
Data Collection
      |
      v
Data Cleaning
      |
      v
Document Representation
      |
      v
NLP Preprocessing
      |
      v
Vocabulary and Inverted Index
      |
      v
Query Processing
      |
      v
Retrieval and Ranking
      |
      v
Evaluation
      |
      v
Search Application
```

Each member should be able to explain how their component connects to the previous and next stages.

### 3.2. Shared Query Testing

All members should participate in testing the system using different query types.

Examples:

```text
Khmer:
    គណិតវិទ្យា
    វិទ្យាសាស្ត្រថ្នាក់ទី៩

English:
    Mathematics
    Physics Grade 12

Cross-language:
    គណិតវិទ្យាទី១២
    Grade 12 Chemistry
```

Members should identify:

- Queries that retrieve the expected books.
- Queries that return irrelevant results.
- Queries that fail because of preprocessing.
- Queries that fail because of missing dictionary terms.
- Queries that produce unexpected ranking results.

### 3.3. Shared Human Relevance Judgments

All members should contribute to evaluating the relevance of retrieved books.

Sam will organize the evaluation process, define the judgment criteria, distribute the workload, and consolidate the final results.

Each member should:

- Review assigned query-document pairs.
- Judge relevance using the agreed 0–2 scale.
- Record unclear cases for discussion.
- Help resolve inconsistent judgments.
- Participate in analyzing retrieval failures.

### 3.4. Integration and Code Review

Every member should:

- Follow the agreed project structure and interfaces.
- Commit code through Git and GitHub.
- Review relevant changes from other members.
- Test their component with the actual project data.
- Report integration issues early.
- Document important implementation decisions.

### 3.5. Final Understanding and Presentation

Every member should be able to explain:

- What an IR system is.
- How book metadata becomes searchable documents.
- How preprocessing affects retrieval.
- How an inverted index works.
- How TF-IDF and BM25 calculate relevance and how they differ.
- How bilingual query expansion works.
- How the system is evaluated.
- What limitations remain in the final implementation.

No member should only understand their assigned module. Everyone should understand the complete system at a conceptual level.

---

## 4. Final Working Principles

1. **Ownership:** Each member is responsible for completing and documenting their assigned component.
2. **Collaboration:** Members should coordinate when their components depend on one another.
3. **Shared Learning:** Everyone should understand the fundamental IR concepts, not just their own implementation.
4. **Simple Application:** Avoid spending excessive time on frontend design or unnecessary backend complexity. The main focus is the IR process.
5. **Reproducibility:** Data processing, indexing, retrieval, and evaluation should be repeatable.
6. **Evidence-Based Evaluation:** Search quality should be demonstrated using query datasets, human relevance judgments, and evaluation metrics rather than relying on a few successful examples.
7. **Integration:** All components should work together as one complete Information Retrieval system.
8. **Development vs Production:** Implement both TF-IDF and BM25 during development and compare them with the same evaluation dataset. For the final application, select one default ranking algorithm based on the evaluation results. BM25 is the preferred candidate, but the choice must be justified by testing. The final website does not need an algorithm selector.
