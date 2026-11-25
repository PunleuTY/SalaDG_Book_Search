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
  const { book, rank } = item
  const grades = book.grade
    ? book.grade.split('|').map((g) => gradeLabel(g.trim())).join(', ')
    : null

  return (
    <article className="card">
      {book.thumbnail_url && (
        <img
          className="cover"
          src={book.thumbnail_url}
          alt=""
          loading="lazy"
          onError={(e) => { e.currentTarget.style.display = 'none' }}
        />
      )}
      <div className="info">
        <p className="rank">#{rank}</p>
        <h3>{book.title}</h3>
        <p className="meta">
          {LANGUAGE_LABELS[book.language] || book.language}
          {book.category_en && ` · ${book.category_en}`}
          {grades && ` · ${grades}`}
        </p>
        <p className="meta">
          {book.views.toLocaleString()} views · {book.downloads.toLocaleString()} downloads
        </p>
        <div className="actions">
          {book.pdf_url ? (
            <>
              <a href={`/api/books/${book.book_id}/pdf/view`} target="_blank" rel="noreferrer">
                View PDF
              </a>
              <a href={`/api/books/${book.book_id}/pdf/download`}>Download</a>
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
  const [options, setOptions] = useState({ languages: [], categories: [], grades: [] })

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // load the dropdown options once, when the page opens
  useEffect(() => {
    fetch('/api/filters')
      .then((res) => res.json())
      .then(setOptions)
      .catch(() => setError('Could not load filters.'))
  }, [])

  async function handleSearch(event) {
    event.preventDefault()
    if (!query.trim()) return

    const params = new URLSearchParams({ q: query })
    if (language) params.set('language', language)
    if (category) params.set('category', category)
    if (grade) params.set('grade', grade)

    setLoading(true)
    setError('')
    try {
      const res = await fetch(`/api/search?${params}`)
      if (!res.ok) throw new Error('Search failed')
      setData(await res.json())
    } catch (err) {
      setError('Something went wrong. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1>Khmer Book Search</h1>

      <form onSubmit={handleSearch}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search books..."
        />
        <button type="submit">Search</button>

        <div>
          <select value={language} onChange={(e) => setLanguage(e.target.value)}>
            <option value="">All languages</option>
            {options.languages.map((l) => (
              <option key={l} value={l}>{LANGUAGE_LABELS[l] || l}</option>
            ))}
          </select>

          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All subjects</option>
            {options.categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          <select value={grade} onChange={(e) => setGrade(e.target.value)}>
            <option value="">All grades</option>
            {options.grades.map((g) => (
              <option key={g} value={g}>{gradeLabel(g)}</option>
            ))}
          </select>
        </div>
      </form>

      {loading && <p>Searching...</p>}
      {error && <p>{error}</p>}

      {data && (
        <div>
          {data.total === 0 ? (
            <p>No books found. Try different words or remove a filter.</p>
          ) : (
            <p>{data.total} books found</p>
          )}
          <ul>
              <div className="results">
                {data.results.map((item) => (
                  <BookCard key={item.book.book_id} item={item} />
                ))}
              </div>
          </ul>
        </div>
      )}
    </div>
  )
}

export default App