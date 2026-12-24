import { useEffect, useState } from 'react'
import { LANGUAGE_LABELS, gradeLabel } from './labels'
import BookPage from './BookPage'
import PdfDialog from './PdfDialog'

const compact = new Intl.NumberFormat('en', { notation: 'compact' })

const HINTS = ['គណិតវិទ្យា ថ្នាក់ទី ១២', 'Grade 12 Physics', 'ភាសាខ្មែរ']

const METHODS = [
  { id: 'bm25', label: 'BM25' },
  { id: 'tfidf', label: 'TF-IDF' },
  { id: 'boolean', label: 'Boolean' },
]

const iconProps = {
  width: 15,
  height: 15,
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 2,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
}

const EyeIcon = () => (
  <svg {...iconProps}>
    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
    <circle cx="12" cy="12" r="3" />
  </svg>
)

const DownloadIcon = () => (
  <svg {...iconProps}>
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
    <polyline points="7 10 12 15 17 10" />
    <line x1="12" y1="15" x2="12" y2="3" />
  </svg>
)

const BookIcon = () => (
  <svg {...iconProps} width={22} height={22}>
    <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
    <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
  </svg>
)

function BookCard({ item }) {
  const { book } = item
  const [pdfOpen, setPdfOpen] = useState(false)
  const grades = book.grade
    ? book.grade.split('|').map((g) => gradeLabel(g.trim())).join(', ')
    : null
  const kind = [LANGUAGE_LABELS[book.language] || book.language, book.category_en]
    .filter(Boolean)
    .join(' · ')

  return (
    <article className="card">
      <a className="cover-wrap" href={`#/book/${book.book_id}`}>
        {book.thumbnail_url ? (
          <img
            className="cover"
            src={book.thumbnail_url}
            alt=""
            loading="lazy"
            onError={(e) => { e.currentTarget.style.display = 'none' }}
          />
        ) : (
          <div className="cover placeholder">No cover</div>
        )}
      </a>

      <div className="info">
        <p className="kind">{kind}</p>
        <h3 title={book.title}>
          <a href={`#/book/${book.book_id}`}>{book.title}</a>
        </h3>
        {grades && <span className="badge">{grades}</span>}

        <p className="stats">
          <span><EyeIcon /> {compact.format(book.views)}</span>
          <span><DownloadIcon /> {compact.format(book.downloads)}</span>
        </p>

        <div className="actions">
          {book.pdf_url ? (
            <>
              <button type="button" onClick={() => setPdfOpen(true)}>
                View PDF
              </button>
              <a
                className="icon-btn"
                href={`/api/books/${book.book_id}/pdf/download`}
                aria-label="Download"
                title="Download"
              >
                <DownloadIcon />
              </a>
            </>
          ) : (
            <span className="meta">PDF not available</span>
          )}
        </div>
      </div>
      {pdfOpen && <PdfDialog book={book} onClose={() => setPdfOpen(false)} />}
    </article>
  )
}

function SearchPage() {
  const [query, setQuery] = useState('')
  const [language, setLanguage] = useState('')
  const [category, setCategory] = useState('')
  const [grade, setGrade] = useState('')
  const [sort, setSort] = useState('popular')
  const [method, setMethod] = useState('bm25')
  const [options, setOptions] = useState({ languages: [], categories: [], grades: [] })

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // when the page opens: load the filter options and the first books
  useEffect(() => {
    fetch('/api/filters')
      .then((res) => res.json())
      .then(setOptions)
      .catch(() => setError('Could not load filters.'))
    runSearch(1)
  }, [])

  // With a search word -> /api/search (ranked by the IR engine).
  // Without one -> /api/browse (most popular or newest books).
  async function runSearch(page = 1, overrides = {}) {
    const f = { query, language, category, grade, sort, method, ...overrides }
    const searching = f.query.trim() !== ''

    const params = new URLSearchParams({ page })
    if (searching) {
      params.set('q', f.query)
      params.set('method', f.method)
    } else {
      params.set('sort', f.sort)
    }
    if (f.language) params.set('language', f.language)
    if (f.category) params.set('category', f.category)
    if (f.grade) params.set('grade', f.grade)

    setLoading(true)
    setError('')
    try {
      const res = await fetch(`${searching ? '/api/search' : '/api/browse'}?${params}`)
      if (res.status === 400) {
        // the query itself is invalid, e.g. a missing parenthesis
        setData(null)
        setError((await res.json()).detail)
        return
      }
      if (!res.ok) throw new Error('Request failed')
      setData(await res.json())
      window.scrollTo({ top: 0 })
    } catch (err) {
      setError('Something went wrong. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  function handleSearch(event) {
    event.preventDefault()
    runSearch(1)
  }

  function trySuggestion(text) {
    setQuery(text)
    runSearch(1, { query: text })
  }

  function chooseCategory(value) {
    setCategory(value)
    runSearch(1, { category: value })
  }

  function chooseLanguage(value) {
    setLanguage(value)
    runSearch(1, { language: value })
  }

  function chooseGrade(value) {
    setGrade(value)
    runSearch(1, { grade: value })
  }

  function chooseSort(value) {
    setSort(value)
    runSearch(1, { sort: value })
  }

  function chooseMethod(value) {
    setMethod(value)
    if (query.trim() !== '') runSearch(1, { method: value })
  }

  function clearFilters() {
    setCategory('')
    setLanguage('')
    setGrade('')
    runSearch(1, { category: '', language: '', grade: '' })
  }

  const browsing = data && data.query === ''

  return (
    <>
      <header className="hero">
        <nav className="topbar on-hero">
          <div className="container">
            <BookIcon />
            <span className="logo">Book Search</span>
          </div>
        </nav>

        <div className="container hero-body">
          <h1>
            Find your next <span className="hl">book</span>
          </h1>
          <p className="tagline">ស្វែងរកសៀវភៅសិក្សា · Search thousands of Sala Digital books</p>

          <form onSubmit={handleSearch} className="searchbar">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by title, subject or grade..."
            />
            <button type="submit">Search</button>
          </form>

          <div className="hints" role="group" aria-label="Search method">
            <span>Method:</span>
            {METHODS.map((m) => (
              <button
                key={m.id}
                type="button"
                className={method === m.id ? 'active' : ''}
                aria-pressed={method === m.id}
                onClick={() => chooseMethod(m.id)}
              >
                {m.label}
              </button>
            ))}
            {method === 'boolean' && <span>Use AND, OR, NOT and ( ) in capitals</span>}
          </div>

          <div className="hints">
            <span>Try:</span>
            {HINTS.map((h) => (
              <button key={h} type="button" onClick={() => trySuggestion(h)}>
                {h}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="container layout">
        <aside className="sidebar">
          <h4>Subject</h4>
          <div className="side-list">
            <button
              className={`side-item ${category === '' ? 'active' : ''}`}
              onClick={() => chooseCategory('')}
            >
              All subjects
            </button>
            {options.categories.map((c) => (
              <button
                key={c}
                className={`side-item ${category === c ? 'active' : ''}`}
                onClick={() => chooseCategory(c)}
              >
                {c}
              </button>
            ))}
          </div>

          <h4>Language</h4>
          <div className="grade-grid">
            <button
              className={`chip small ${language === '' ? 'active' : ''}`}
              onClick={() => chooseLanguage('')}
            >
              All
            </button>
            {options.languages.map((l) => (
              <button
                key={l}
                className={`chip small ${language === l ? 'active' : ''}`}
                onClick={() => chooseLanguage(l)}
              >
                {LANGUAGE_LABELS[l] || l}
              </button>
            ))}
          </div>

          <h4>Grade</h4>
          <div className="grade-grid">
            <button
              className={`chip small ${grade === '' ? 'active' : ''}`}
              onClick={() => chooseGrade('')}
            >
              All
            </button>
            {options.grades.map((g) => (
              <button
                key={g}
                className={`chip small ${grade === g ? 'active' : ''}`}
                onClick={() => chooseGrade(g)}
              >
                {/^\d+$/.test(g) ? g : gradeLabel(g)}
              </button>
            ))}
          </div>

          {(category || language || grade) && (
            <button className="clear" onClick={clearFilters}>Clear filters</button>
          )}
        </aside>

        <section className="content">
          {loading && <p className="notice">Loading...</p>}
          {error && <p className="notice">{error}</p>}

          {data && (
            <>
              {browsing ? (
                <div className="section-head">
                  <h2>{sort === 'new' ? 'Newest books' : 'Popular books'}</h2>
                  <div className="sorts">
                    <button
                      className={`chip ${sort === 'popular' ? 'active' : ''}`}
                      onClick={() => chooseSort('popular')}
                    >
                      Popular
                    </button>
                    <button
                      className={`chip ${sort === 'new' ? 'active' : ''}`}
                      onClick={() => chooseSort('new')}
                    >
                      Newest
                    </button>
                  </div>
                </div>
              ) : data.total === 0 ? (
                <p className="notice">No books found. Try different words or remove a filter.</p>
              ) : (
                <div className="section-head">
                  <h2>
                    {data.total.toLocaleString()} {data.total === 1 ? 'book' : 'books'} found
                  </h2>
                </div>
              )}

              {browsing && data.total === 0 && (
                <p className="notice">No books match these filters.</p>
              )}

              <div className="results">
                {data.results.map((item) => (
                  <BookCard key={item.book.book_id} item={item} />
                ))}
              </div>

              {data.total_pages > 1 && (
                <div className="pager">
                  <button onClick={() => runSearch(data.page - 1)} disabled={data.page <= 1}>
                    Previous
                  </button>
                  <span>Page {data.page} of {data.total_pages}</span>
                  <button
                    onClick={() => runSearch(data.page + 1)}
                    disabled={data.page >= data.total_pages}
                  >
                    Next
                  </button>
                </div>
              )}
            </>
          )}
        </section>
      </main>
    </>
  )
}

// reads the book ID from the address: localhost:5173/#/book/<id>
function useBookId() {
  const read = () => {
    const match = window.location.hash.match(/^#\/book\/(.+)$/)
    return match ? match[1] : null
  }
  const [id, setId] = useState(read)

  useEffect(() => {
    const onChange = () => setId(read())
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return id
}

function App() {
  const bookId = useBookId()
  return (
    <>
      {/* the search page stays loaded (just hidden), so Back keeps your results */}
      <div hidden={Boolean(bookId)}>
        <SearchPage />
      </div>
      {bookId && <BookPage bookId={bookId} />}
    </>
  )
}

export default App