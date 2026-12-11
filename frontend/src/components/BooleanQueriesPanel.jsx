import { useState } from 'react'
import { Check, Copy, SearchCheck } from 'lucide-react'

export default function BooleanQueriesPanel({ queries }) {
  const [copiedId, setCopiedId] = useState(null)

  if (!queries?.length) return null

  async function handleCopy(queryId, queryText) {
    try {
      await navigator.clipboard.writeText(queryText)
      setCopiedId(queryId)
      setTimeout(() => {
        setCopiedId((current) => (current === queryId ? null : current))
      }, 2000)
    } catch {
      // Fallback if clipboard API is unavailable
      setCopiedId(null)
    }
  }

  return (
    <details className="rm-surface rounded-xl border p-4">
      <summary className="flex min-h-11 cursor-pointer items-center gap-2 text-sm font-medium text-rm-ink">
        <SearchCheck className="h-4 w-4 text-rm-cyan" />
        Search strategy: {queries.length} Boolean queries
      </summary>

      <div className="mt-4 space-y-4">
        {queries.map((item, idx) => {
          const isCopied = copiedId === item.id
          return (
            <div
              key={item.id || idx}
              className="rm-surface-muted rounded-xl border p-4"
            >
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-rm-cyan-soft px-2 py-0.5 text-[11px] font-semibold text-rm-cyan">
                    Query {idx + 1}
                  </span>
                  <span className="text-xs font-semibold text-rm-ink">{item.focus}</span>
                  <span className="rm-chip rounded-full px-2.5 py-0.5 text-[11px] font-medium">
                    {item.target_scope}
                  </span>
                  {item.date_filter_hint && (
                    <span className="rm-chip rounded-full px-2.5 py-0.5 text-[11px]">
                      Years: {item.date_filter_hint}
                    </span>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => handleCopy(item.id, item.query)}
                  className={`rm-copy-button inline-flex min-h-11 items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${
                    isCopied ? 'rm-copy-button--copied' : ''
                  }`}
                >
                  {isCopied ? (
                    <>
                      <Check className="h-3.5 w-3.5" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" />
                      Copy Query
                    </>
                  )}
                </button>
              </div>

              <pre className="rm-input max-w-full overflow-x-auto whitespace-pre-wrap rounded-lg border p-3 font-mono text-xs leading-relaxed text-rm-ink [overflow-wrap:anywhere]">
                {item.query}
              </pre>

              <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-rm-muted">
                <p className="leading-relaxed">{item.rationale}</p>
                {item.operators_used?.length > 0 && (
                  <div className="flex items-center gap-1.5">
                    <span className="text-[11px] text-rm-subtle">Operators:</span>
                    {item.operators_used.map((op) => (
                      <span
                        key={op}
                        className="rm-chip rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold"
                      >
                        {op}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </details>
  )
}
