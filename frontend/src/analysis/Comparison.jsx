import { useState } from 'react'
import { apiDownload } from '../shared/api.js'
import {
  affectedSegments,
  formatKpi,
  formatKpiChange,
  formatPercent,
  formatSeconds,
  formatSecondsChange,
  kpiLabel,
} from './results.js'

function Comparison({ comparison }) {
  const [downloadError, setDownloadError] = useState('')
  const segments = affectedSegments(comparison)

  async function download() {
    setDownloadError('')
    try {
      const file = await apiDownload(`/analysis/comparisons/${comparison.id}/export`)
      saveFile(file, `comparison-${comparison.id}.csv`)
    } catch (error) {
      setDownloadError(error.message)
    }
  }

  return (
    <section className="results-comparison" aria-labelledby="comparison-title">
      <div className="results-heading">
        <h2 id="comparison-title">{comparison.title}</h2>
        <button type="button" onClick={download}>Shkarko CSV</button>
      </div>
      {downloadError && <p role="alert">{downloadError}</p>}
      {comparison.comparability === 'WITH_WARNINGS' && (
        <p className="results-warning" role="note">
          Kujdes: simulimet kanë rrjedha trafiku ose farë të ndryshme, prandaj
          ndryshimet nuk vijnë vetëm nga kufizimet.
        </p>
      )}
      <ResultsTable
        caption="Treguesit"
        headings={['Treguesi', 'Baza', 'Varianti', 'Ndryshimi', 'Në përqindje']}
        rows={Object.entries(comparison.deltas).map(([kpi, delta]) => [
          kpiLabel(kpi),
          formatKpi(kpi, comparison.baseline.values[kpi]),
          formatKpi(kpi, comparison.variant.values[kpi]),
          formatKpiChange(kpi, delta),
          formatPercent(comparison.percent_changes[kpi]),
        ])}
      />
      {segments.length === 0 ? (
        <p>Asnjë segment rrugor nuk u ngadalësua.</p>
      ) : (
        <ResultsTable
          caption="Segmentet që u ngadalësuan më shumë (koha mesatare)"
          headings={['Segmenti', 'Baza', 'Varianti', 'Ndryshimi']}
          rows={segments.map((segment) => [
            segment.id,
            formatSeconds(segment.baseline),
            formatSeconds(segment.variant),
            formatSecondsChange(segment.delta),
          ])}
        />
      )}
    </section>
  )
}

/** The first cell of every row is its name, so it must be unique. */
function ResultsTable({ caption, headings, rows }) {
  return (
    <div className="results-table">
      <table>
        <caption>{caption}</caption>
        <thead>
          <tr>
            {headings.map((heading) => (
              <th key={heading} scope="col">{heading}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, ...values]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              {values.map((value, index) => (
                <td key={headings[index + 1]}>{value}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function saveFile(file, name) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(file)
  link.download = name
  link.click()
  URL.revokeObjectURL(link.href)
}

export default Comparison
