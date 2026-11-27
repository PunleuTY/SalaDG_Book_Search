export const LANGUAGE_LABELS = { KH: 'Khmer', EN: 'English', CN: 'Chinese' }

const GRADE_LABELS = {
  preschool: 'Preschool',
  primary: 'Primary',
  lower_secondary: 'Lower secondary',
  secondary: 'Secondary',
  upper_secondary: 'Upper secondary',
  bachelor: 'Bachelor',
  master: 'Master',
}

export const gradeLabel = (g) => GRADE_LABELS[g] || `Grade ${g}`

export function gradesText(grade) {
  if (!grade) return null
  return grade.split('|').map((g) => gradeLabel(g.trim())).join(', ')
}