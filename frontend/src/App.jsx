import { useEffect, useState } from 'react'

const LANGUAGE_LABELS = { KH: 'Khmer', EN: 'English', CN: 'Chinese' }
const GRADE_LABELS = {
  preschool: 'Preschool',
  primary: 'Primary',
  lower_secondary: 'Lower secondary',
  secondary: 'Secondary',
  upper_secondary: 'Upper secondary',
  bachelor: 'Bachelor',
  master: 'Master',
}
const gradeLabel = (g) => GRADE_LABELS[g] || `Grade ${g}`

function BookCard({ item }) {
  const { book } = item
  const grades = book.grade
    ? book.grade.split('|').map((g) => gradeLabel(g.trim())).join(', ')
    : null

  return (
    <article className="card">
      <div className="cover-wrap">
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
      </div>

      <div className="info">
        <h3 title={book.title}>{book.title}</h3>
        <div className="badges">
          <span className="badge">{LANGUAGE_LABELS[book.language] || book.language}</span>
          {book.category_en && <span className="badge">{book.category_en}</span>}
          {grades && <span className="badge">{grades}</span>}
        </div>
        <p className="meta">
          {book.views.toLocaleString()} views · {book.downloads.toLocaleString()} downloads
        </p>
        <div className="actions">
          {book.pdf_url ? (
            <>
              <a href={`/api/books/${book.book_id}/pdf/view`} target="_blank" rel="noreferrer">
                View PDF
              </a>
              <a className="secondary" href={`/api/books/${book.book_id}/pdf/download`}>
                Download
              </a>
            </>
          ) : (
            <span className="meta">PDF not available</span>
          )}
        </div>
      </div>
    </article>
  )
}

function App() {
  const [query, setQuery] = useState('')
  const [language, setLanguage] = useState('')
  const [category, setCategory] = useState('')
  const [grade, setGrade] = useState('')
  const [sort, setSort] = useState('popular')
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
    const f = { query, language, category, grade, sort, ...overrides }
    const searching = f.query.trim() !== ''

    const params = new URLSearchParams({ page })
    if (searching) params.set('q', f.query)
    else params.set('sort', f.sort)
    if (f.language) params.set('language', f.language)
    if (f.category) params.set('category', f.category)
    if (f.grade) params.set('grade', f.grade)

    setLoading(true)
    setError('')
    try {
      const res = await fetch(`${searching ? '/api/search' : '/api/browse'}?${params}`)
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

  const browsing = data && data.query === ''

  return (
    <>
      <nav className="topbar">
        <div className="container">
          <span className="logo">Book Search</span>
        </div>
      </nav>

      <header className="hero">
        <div className="container">
          <h1>Find your next book</h1>
          <p>Search Sala Digital educational books by title, subject or grade</p>

          <form onSubmit={handleSearch} className="searchbar">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search books... e.g. គណិតវិទ្យា ថ្នាក់ទី ១២"
            />
            <button type="submit">Search</button>
          </form>
        </div>
      </header>

      <main className="container">
        <div className="toolbar">
          <div className="chips">
            <button
              className={`chip ${category === '' ? 'active' : ''}`}
              onClick={() => chooseCategory('')}
            >
              All subjects
            </button>
            {options.categories.map((c) => (
              <button
                key={c}
                className={`chip ${category === c ? 'active' : ''}`}
                onClick={() => chooseCategory(c)}
              >
                {c}
              </button>
            ))}
          </div>

          <div className="filters">
            <select value={language} onChange={(e) => chooseLanguage(e.target.value)}>
              <option value="">All languages</option>
              {options.languages.map((l) => (
                <option key={l} value={l}>{LANGUAGE_LABELS[l] || l}</option>
              ))}
            </select>

            <select value={grade} onChange={(e) => chooseGrade(e.target.value)}>
              <option value="">All grades</option>
              {options.grades.map((g) => (
                <option key={g} value={g}>{gradeLabel(g)}</option>
              ))}
            </select>
          </div>
        </div>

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
              <p className="count">{data.total.toLocaleString()} books found</p>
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
      </main>
    </>
  )
}

export default App