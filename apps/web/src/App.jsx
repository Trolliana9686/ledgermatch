
import { useState } from 'react'
import { downloadCsv } from './csvExport'
import './App.css'

function App() {
  const [internalFile, setInternalFile] = useState(null)
  const [bankFile, setBankFile] = useState(null)
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleReconcile(event) {
    event.preventDefault()

    if (!internalFile || !bankFile) {
      setError('Please select both CSV files.')
      return
    }

    setLoading(true)
    setError('')
    setResults(null)

    const formData = new FormData()
    formData.append('file1', internalFile)
    formData.append('file2', bankFile)

    try {
      const response = await fetch('/reconcile', {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        throw new Error(`Reconciliation failed: ${response.status}`)
      }

      const data = await response.json()
      setResults(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const summary = results?.summary

  function handleExport(type) {
    if (!results) return

    const exportConfigs = {
      matched: {
        filename: 'marketflow-matched.csv',
        rows: results.matched_transactions ?? [],
        columns: [
          { key: 'internal_description', label: 'Internal Description' },
          { key: 'bank_description', label: 'Bank Description' },
          { key: 'internal_date', label: 'Internal Date' },
          { key: 'bank_date', label: 'Bank Date' },
          { key: 'internal_amount', label: 'Internal Amount' },
          { key: 'bank_amount', label: 'Bank Amount' },
          { key: 'confidence_score', label: 'Confidence Score' },
          { key: 'match_type', label: 'Match Type' },
        ],
      },
      internal: {
        filename: 'marketflow-unmatched-internal.csv',
        rows: results.unmatched_internal ?? [],
        columns: [
          { key: 'date', label: 'Date' },
          { key: 'amount', label: 'Amount' },
          { key: 'description', label: 'Description' },
        ],
      },
      bank: {
        filename: 'marketflow-unmatched-bank.csv',
        rows: results.unmatched_bank ?? [],
        columns: [
          { key: 'date', label: 'Date' },
          { key: 'amount', label: 'Amount' },
          { key: 'description', label: 'Description' },
        ],
      },
    }

    const config = exportConfigs[type]
    if (!config) return

    try {
      downloadCsv(config.filename, config.rows, config.columns)
    } catch (err) {
      setError(err.message)
    }
  }


  return (
    <div className="dashboard">
      <header>
        <h1>MarketFlow</h1>
        <p>Financial Transaction Reconciliation</p>
      </header>

      <section className="panel">
        <h2>Upload Financial Records</h2>

        <form onSubmit={handleReconcile}>
          <div className="upload-grid">
            <label>
              Internal Ledger (CSV)
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setInternalFile(e.target.files?.[0] ?? null)
                  setResults(null)
                }}
              />
            </label>

            <label>
              Bank Statement (CSV)
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setBankFile(e.target.files?.[0] ?? null)
                  setResults(null)
                }}
              />
            </label>
          </div>

          <button type="submit" disabled={loading}>
            {loading ? 'Reconciling...' : 'Run Reconciliation'}
          </button>
        </form>

        {error && <p className="error" role="alert">{error}</p>}
      </section>

      {summary && (
        <>
          <section className="metrics">
            <div className="metric">
              <span>Match Rate</span>
              <strong>{(summary.match_rate * 100).toFixed(0)}%</strong>
            </div>

            <div className="metric">
              <span>Matched</span>
              <strong>{summary.matched_count}</strong>
            </div>

            <div className="metric">
              <span>Requires Review</span>
              <strong>{summary.ambiguous_count}</strong>
            </div>

            <div className="metric">
              <span>Unmatched Internal</span>
              <strong>{summary.unmatched_internal_count}</strong>
            </div>

            <div className="metric">
              <span>Unmatched Bank</span>
              <strong>{summary.unmatched_bank_count}</strong>
            </div>
          </section>

          <section className="panel">
            <h2>Matched Transactions</h2>
            <button
              type="button"
              onClick={() => handleExport('matched')}
              disabled={!results?.matched_transactions?.length}
              >
              Export Matched CSV
              </button>

            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Internal Description</th>
                    <th>Bank Description</th>
                    <th>Amount</th>
                    <th>Confidence</th>
                    <th>Classification</th>
                  </tr>
                </thead>
                <tbody>
                  {(results.matched_transactions ?? []).map((tx, index) => (
                    <tr key={index}>
                      <td>{tx.internal_description}</td>
                      <td>{tx.bank_description}</td>
                      <td>{tx.internal_amount}</td>
                      <td>{Math.round(tx.confidence_score * 100)}%</td>
                      <td>{tx.match_type}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel">
            <h2>Transactions Requiring Review</h2>
            {(results.ambiguous_matches ?? []).length === 0
              ? <p>No ambiguous transactions found.</p>
              : (results.ambiguous_matches ?? []).map((item, index) => (
                  <pre key={index}>{JSON.stringify(item, null, 2)}</pre>
                ))}
          </section>

          <section className="panel">
            <h2>Unmatched Transactions</h2>
            <div className="export-actions">
           <button
            type="button"
            onClick={() => handleExport('internal')}
            disabled={!results?.unmatched_internal?.length}
            >
            Export Internal CSV
           </button>

          <button
          type="button"
          onClick={() => handleExport('bank')}
          disabled={!results?.unmatched_bank?.length}
          >
    Export Bank CSV
  </button>
</div>
            <div className="upload-grid">
              <div>
                <h3>Internal</h3>
                <pre>{JSON.stringify(results.unmatched_internal, null, 2)}</pre>
              </div>
              <div>
                <h3>Bank</h3>
                <pre>{JSON.stringify(results.unmatched_bank, null, 2)}</pre>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  )
}

export default App
