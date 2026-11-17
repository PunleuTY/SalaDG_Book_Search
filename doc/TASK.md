# Sala Digital Book Search Engine

## Information Retrieval Course Project

### 1. Project Overview

The Sala Digital Book Search Engine is an Information Retrieval (IR) project that aims to develop a searchable collection of educational books from the Ministry of Education, Youth and Sport's Sala Digital platform.

The project will collect book metadata through Sala Digital's GraphQL API, clean and transform the collected data, preprocess searchable text, and build an Information Retrieval index. Users will be able to search for books using keywords and retrieve relevant results based on different retrieval and ranking methods.

The system will provide a simple website where users can search for books, view book information, and access the original PDF files for viewing or downloading.

The primary focus of this project is to understand and implement the fundamental concepts of Information Retrieval, including document representation, text preprocessing, indexing, retrieval, ranking, and evaluation. The website will serve as an interface for demonstrating the implemented IR system rather than being the main development focus.

### 2. Project Objectives

The project aims to:

1. Collect educational book metadata from Sala Digital through its GraphQL API.
2. Develop a reusable data pipeline for fetching, cleaning, preprocessing, and storing book data.
3. Apply Khmer and English text preprocessing techniques to prepare searchable document representations.
4. Build a custom inverted index for efficient document retrieval.
5. Implement Boolean retrieval using AND, OR, and NOT operators.
6. Implement and compare ranking methods, including TF-IDF with cosine similarity and BM25.
7. Evaluate retrieval effectiveness using standard IR evaluation metrics.
8. Develop a simple website that allows users to search, view, and download books.

### 3. Data Source and Document Collection

**Primary data source:** Sala Digital

Website: https://sala.moeys.gov.kh/

Data will be collected through the platform's GraphQL API, using the `getAllBooks` query to retrieve book information.

Each book contains metadata such as:

- Book ID and title
- Author and prepared-by information
- Publisher and publication year
- Category and subcategories
- Tags and taxonomies
- Language and education level
- Grade and subject
- Views and downloads
- Thumbnail and PDF file URLs
- Creation and update timestamps

The project will initially focus on metadata-based retrieval. The actual PDF content will not be indexed in the initial implementation. PDF files will be accessed through their original source URLs.

### 4. Document Representation

Each book will be represented as a structured document containing searchable text and metadata.

**4.1 Searchable fields**

The following fields will contribute to the document's searchable text:

| Field         | Description                                     |
| ------------- | ----------------------------------------------- |
| Title         | Book title                                      |
| Author        | Book author                                     |
| Prepared By   | Book preparation organization or contributor    |
| Tags          | Keywords associated with the book               |
| Category      | Main book category                              |
| Subcategories | More specific topics                            |
| Taxonomies    | Grade, education level, and subject information |
| Organization  | Publishing or contributing organization         |

The system will preserve individual fields rather than combining the original database records into one unstructured text field. This allows the IR engine to apply different weights to different fields during ranking.

**4.2 Structured metadata**

Other information will be stored separately for filtering, display, and document management:

- Unique document ID
- Language
- Publication year
- Grade and education level
- Subject and category
- View and download counts
- PDF URL and thumbnail URL
- Download availability
- Creation and update timestamps

The database will preserve the original metadata where possible, including optional fields with missing values.

### 5. Data Pipeline

The project will implement a reusable pipeline that can be executed through a single command.

Example:

`python -m pipeline.run`

The pipeline will perform the following operations:

**Step 1: Data Collection**

- Connect to Sala Digital's GraphQL API.
- Fetch available book records.
- Save raw API responses for recovery and reproducibility.

**Step 2: Data Cleaning and Validation**

- Validate required fields and data types.
- Identify and remove duplicate records.
- Handle missing or invalid metadata.
- Validate PDF and thumbnail URLs where possible.
- Identify new, updated, unchanged, and invalid records.

**Step 3: Text Extraction and Transformation**

- Extract searchable text from the selected metadata fields.
- Preserve the original structured metadata.
- Prepare documents for NLP preprocessing.

**Step 4: NLP Preprocessing**

- Normalize Khmer Unicode text.
- Apply Khmer and English tokenization.
- Remove appropriate stopwords.
- Prepare clean tokens for indexing.

**Step 5: Database Storage**

- Store book metadata in SQLite.
- Insert new records.
- Update existing records when their source data changes.
- Avoid duplicating records across pipeline executions.

**Step 6: Index Construction**

- Build or update the vocabulary.
- Generate the inverted index.
- Calculate term frequencies and document frequencies.
- Prepare document statistics required for ranking.

**Step 7: Pipeline Reporting**

Generate a report containing:

- Total records fetched
- New records inserted
- Existing records updated
- Unchanged records
- Invalid or skipped records
- Number of documents processed and indexed
- Pipeline execution status and errors

The pipeline should be safe to execute repeatedly. It should support future daily or weekly scheduling without requiring manual data processing.

### 6. Information Retrieval Components

The project will implement the following IR components.

**6.1 Text Preprocessing**

Prepare book metadata for retrieval by applying text normalization, tokenization, and stopword removal.

Both Khmer and English text will be considered because the source contains multilingual metadata.

**6.2 Document Indexing**

Build a custom inverted index that maps terms to the documents containing them.

The index will store information such as:

- Term ID and vocabulary mapping
- Document IDs associated with each term
- Term frequency (TF)
- Document frequency (DF)
- Document length
- Other statistics required for ranking

**6.3 Boolean Retrieval**

Implement Boolean query processing with:

- AND: retrieve documents containing all specified terms.
- OR: retrieve documents containing at least one specified term.
- NOT: exclude documents containing specified terms.

**6.4 Ranked Retrieval**

Implement and compare two ranking approaches:

- **TF-IDF and Cosine Similarity:** Represent queries and documents using term weights and rank documents based on cosine similarity.
- **BM25:** Rank documents using term frequency, inverse document frequency, and document-length normalization.

The system may apply field weighting so that matches in titles and other important fields contribute more strongly to document relevance.

**6.5 Search and Filtering**

Users should be able to search using keywords and optionally filter results by available metadata, such as:

- Grade or education level
- Subject or category
- Language
- Publication year

The system should return ranked book results with relevant metadata and source links.

### 7. Evaluation

The project will evaluate retrieval performance using a collection of representative search queries.

**7.1 Evaluation Dataset**

- Prepare approximately 50 representative search queries.
- Include Khmer and English queries where appropriate.
- Retrieve candidate documents using the implemented retrieval methods.
- Assign relevance judgments to retrieved documents.

**7.2 Relevance Judgment**

Use a three-level relevance scale:

| Score | Meaning            |
| ----- | ------------------ |
| 0     | Not relevant       |
| 1     | Partially relevant |
| 2     | Highly relevant    |

More than one team member should participate in relevance judgment to reduce individual bias.

**7.3 Evaluation Metrics**

The project will use:

- Precision@K
- Recall@K
- F1-score
- Mean Average Precision (MAP)
- Normalized Discounted Cumulative Gain (NDCG)

**7.4 Comparative Analysis**

Compare Boolean retrieval, TF-IDF with cosine similarity, and BM25.

Analyze their differences in retrieval effectiveness, ranking quality, and limitations, particularly for multilingual and Khmer search queries.

### 8. System Architecture

The system will use a lightweight architecture that separates data preparation, the IR engine, persistent storage, and the website.

**8.1 Data Pipeline Architecture**

Sala Digital GraphQL API → Data Collection → Data Cleaning → Text Transformation → NLP Preprocessing → SQLite Database and IR Index.

The pipeline operates independently of the website and can be executed whenever updated data is required.

**8.2 Search Application Architecture**

User → Simple Web Interface → FastAPI Backend → IR Search Engine → Inverted Index → SQLite Metadata → Search Results.

The backend will coordinate search requests and retrieve corresponding book metadata. The IR engine will remain a separate Python module so that retrieval algorithms can be developed and tested independently of the web application.

**8.3 Main Components**

| Component         | Responsibility                                       |
| ----------------- | ---------------------------------------------------- |
| Data Pipeline     | Fetch, clean, transform, and update book records     |
| NLP Module        | Normalize and tokenize searchable text               |
| Indexing Module   | Build and manage the inverted index                  |
| Retrieval Module  | Process Boolean queries and ranked retrieval         |
| Ranking Module    | Calculate TF-IDF, cosine similarity, and BM25 scores |
| Evaluation Module | Evaluate and compare retrieval effectiveness         |
| Database          | Store structured book metadata                       |
| Backend           | Expose search and book information through APIs      |
| Frontend          | Provide a simple search and book browsing interface  |

### 9. Technology Stack

| Component               | Technology                                         |
| ----------------------- | -------------------------------------------------- |
| Programming Language    | Python                                             |
| Data Collection         | Python, GraphQL API                                |
| NLP and Preprocessing   | Python, Khmer NLP tools                            |
| Data Storage            | SQLite                                             |
| Indexing                | Custom Python Inverted Index                       |
| Retrieval Algorithms    | Boolean Retrieval, TF-IDF, Cosine Similarity, BM25 |
| Backend                 | FastAPI                                            |
| Frontend                | HTML, CSS, Bootstrap, Jinja2                       |
| Evaluation and Analysis | Python, pandas                                     |
| Version Control         | Git and GitHub                                     |
| Scheduling              | Cron (optional)                                    |

The project will avoid unnecessary infrastructure and external search engines such as Elasticsearch. The core retrieval and ranking components will be implemented by the team to demonstrate understanding of IR concepts.

### 10. Team Responsibilities

| Member             | Assigned Task                      | Main Responsibilities                                                                                                                                   |
| ------------------ | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Song Kimleangchhay | Data Collection & Cleaning         | GraphQL data fetching, raw data management, data validation, duplicate removal, missing-value handling, incremental updates, and data quality reporting |
| Srey Sitharath     | Khmer NLP Preprocessing & Indexing | Khmer text normalization, tokenization, stopword handling, vocabulary construction, inverted index, term statistics, and Boolean retrieval              |
| Ty Punleu          | Ranking Algorithms & Retrieval     | TF-IDF, cosine similarity, BM25 implementation, ranking comparison, and query processing experiments                                                    |
| Sam Sotheara       | IR Evaluation & Search Analysis    | Query dataset preparation, relevance judgments, Precision, Recall, F1, MAP, NDCG, and comparative result analysis                                       |
| Phon Seaklang      | Search Application & Integration   | Simple search website, search interface, metadata filters, result display, view and download links, and integration with the IR engine                  |

### 11. Expected Deliverables

At the end of the project, the team expects to deliver:

1. A collected and cleaned Sala Digital book dataset.
2. A reusable automated data pipeline.
3. A structured SQLite database containing book metadata.
4. A Khmer and English text preprocessing module.
5. A custom vocabulary and inverted index.
6. Boolean retrieval implementation.
7. TF-IDF, cosine similarity, and BM25 ranking implementations.
8. An evaluation dataset and comparative evaluation report.
9. A simple functional website for searching, viewing, and downloading books.
10. Project documentation, source code, and a final demonstration.

### 12. Project Scope and Limitations

The initial implementation focuses on searching book metadata rather than extracting and indexing the full content of PDF documents.

Search effectiveness will therefore depend on the availability and quality of metadata provided by Sala Digital. Some books may have missing authors, subjects, tags, or other descriptive information.

The system will preserve original PDF links and will not host or redistribute book files independently.

The project prioritizes implementing and evaluating fundamental Information Retrieval techniques rather than building a large-scale production application.
