import { useEffect } from "react";
import { createPortal } from "react-dom";

export default function PdfDialog({ book, onClose }) {
  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const onKeyDown = (event) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [onClose]);

  return createPortal(
    <div
      className="pdf-backdrop"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        className="pdf-dialog"
        role="dialog"
        aria-modal="true"
        aria-label={`${book.title} PDF preview`}
      >
        <div className="pdf-header">
          <h2>{book.title}</h2>
          <div className="pdf-header-actions">
            <a href={`/api/books/${book.book_id}/pdf/download`}>Download</a>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close PDF dialog"
              title="Close"
            >
              <span aria-hidden="true">×</span>
            </button>
          </div>
        </div>
        <iframe
          className="pdf-frame"
          src={`/api/books/${book.book_id}/pdf/view`}
          title={`${book.title} PDF`}
        />
      </div>
    </div>,
    document.body,
  );
}
