
function escapeCsv(value) {
  if (value === null || value === undefined) return ''

  const text = String(value)

  // Prevent spreadsheet applications interpreting CSV as formulas.
  const safe = /^[\s]*[=+\-@\t\r]/.test(text)
    ? `'${text}`
    : text

  return `"${safe.replace(/"/g, '""')}"`
}

export function downloadCsv(filename, rows, columns) {
  if (!rows || rows.length === 0) {
    throw new Error('No records available to export.')
  }

  const header = columns.map((col) => escapeCsv(col.label)).join(',')

  const body = rows.map((row) =>
    columns.map((col) => escapeCsv(row[col.key])).join(',')
  )

  const content = [header, ...body].join('\r\n')
  const blob = new Blob(['\uFEFF', content], {
    type: 'text/csv;charset=utf-8;',
  })

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)

  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
