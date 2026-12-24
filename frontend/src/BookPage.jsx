import { useEffect, useState } from 'react'
import { LANGUAGE_LABELS, gradesText } from './labels'
import PdfDialog from './PdfDialog'

function formatDate(value) {
  if (!value) return null
  return new Date(value).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric',
  })
}

function Fact({ label, children }) {
  if (!children) return null
  return (
    <>
      <dt>{label}</dt>
      <dd>{children}</dd>
    </>
  )
}

export default function BookPage({ bookId }) {
  const [book, setBook] = useState(null)
  const [error, setError] = useState('')
  const [pdfOpen, setPdfOpen] = useState(false)

  useEffect(() => {
    setBook(null)
    setError('')
    setPdfOpen(false)
    window.scrollTo({ top: 0 })

    fetch(`/api/books/${bookId}`)
      .then((res) => {
        if (res.status === 404) throw new Error('This book was not found.')
        if (!res.ok) throw new Error('Something went wrong. Please try again.')
        return res.json()
      })
      .then(setBook)
      .catch((err) =>
        setError(err instanceof TypeError ? 'Cannot reach the server.' : err.message)
      )
  }, [bookId])

  const topics = book
    ? [...new Set([...book.subcategories_en, ...book.subcategories_kh])].join(', ')
    : ''

  return (
    <>
      <nav className="topbar">
        <div className="container">
          <a className="back" href="#/">← Back to search</a>
        </div>
      </nav>

      <main className="container detail">
        {error && <p className="notice">{error}</p>}
        {!book && !error && <p className="notice">Loading...</p>}

        {book && (
          <div className="detail-card">
            <div className="detail-cover">
              {book.thumbnail_url ? (
                <img src={book.thumbnail_url} alt="" />
              ) : (
                <div className="placeholder">No cover</div>
              )}
            </div>

            <div className="detail-info">
              <h1>{book.title}</h1>

              <div className="badges">
                <span className="badge">{LANGUAGE_LABELS[book.language] || book.language}</span>
                {book.category_en && <span className="badge">{book.category_en}</span>}
                {gradesText(book.grade) && <span className="badge">{gradesText(book.grade)}</span>}
              </div>

              <dl className="facts">
                <Fact label="Subject">
                  {[book.category_en, book.category_kh].filter(Boolean).join(' · ')}
                </Fact>
                <Fact label="Topics">{topics}</Fact>
                <Fact label="Grade">{gradesText(book.grade) || 'Not specified'}</Fact>
                <Fact label="Language">{LANGUAGE_LABELS[book.language] || book.language}</Fact>
                <Fact label="Views">{book.views.toLocaleString()}</Fact>
                <Fact label="Downloads">{book.downloads.toLocaleString()}</Fact>
                <Fact label="Added">{formatDate(book.created_at)}</Fact>
                <Fact label="Updated">{formatDate(book.updated_at)}</Fact>
              </dl>

              {book.tags.length > 0 && (
                <div className="tags">
                  {book.tags.map((t) => (
                    <span key={t} className="tag">{t}</span>
                  ))}
                </div>
              )}

              <div className="actions">
                {book.pdf_url ? (
                  <>
                    <button type="button" onClick={() => setPdfOpen(true)}>
                      View PDF
                    </button>
                    <a className="secondary" href={`/api/books/${book.book_id}/pdf/download`}>
                      Download
                    </a>
                  </>
                ) : (
                  <span className="meta">PDF not available for this book</span>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
      {book && pdfOpen && <PdfDialog book={book} onClose={() => setPdfOpen(false)} />}
    </>
  )
}