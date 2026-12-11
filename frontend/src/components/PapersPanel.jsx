import { ChevronDown, ExternalLink, FileSearch } from 'lucide-react'

const VERIFICATION_STYLES = {
  Verified: 'rm-verification-verified',
  Mismatch: 'rm-verification-mismatch',
  'Unable to Verify': 'rm-verification-unavailable',
}

function getAuthors(paper) {
  return (paper.authorships || [])
    .map((authorship) => authorship.author?.display_name)
    .filter(Boolean)
}

function getDoiUrl(doi) {
  if (!doi) return null
  return `https://doi.org/${doi.replace(/^(https?:\/\/doi\.org\/|doi:)/i, '')}`
}

export default function PapersPanel({ papers = [] }) {
  if (!papers.length) return null

  return (
    <details className="rm-surface mt-5 overflow-hidden rounded-xl border">
      <summary className="rm-control flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 px-3 py-3 sm:px-4">
        <span className="flex min-w-0 items-center gap-2 text-sm font-semibold text-rm-ink">
          <FileSearch className="h-4 w-4 text-rm-cyan" />
          {papers.length} retrieved publications
        </span>
        <ChevronDown className="h-4 w-4 text-rm-muted" />
      </summary>
      <div className="divide-y divide-rm-line border-t border-rm-line">
        {papers.map((paper) => {
          const authors = getAuthors(paper)
          const doiUrl = getDoiUrl(paper.doi)
          const journal = paper.primary_location?.source?.display_name
          const verification = paper.crossref_verification || {
            status: 'Unable to Verify',
            details: 'Crossref verification was unavailable.',
          }

          return (
            <details
              key={paper.id || paper.doi || paper.title}
              id={`paper-${paper.citation_id}`}
              className="group min-w-0 px-3 py-3 transition-colors open:bg-rm-surface-muted sm:px-4"
            >
              <summary className="grid min-w-0 cursor-pointer list-none grid-cols-[auto_minmax(0,1fr)] items-start gap-x-2 gap-y-2 sm:grid-cols-[auto_minmax(0,1fr)_auto] sm:gap-3">
                <span className="rm-chip row-span-2 mt-0.5 min-w-8 rounded px-1.5 py-0.5 text-center font-mono text-[11px] font-semibold sm:row-span-1">
                  {paper.citation_id}
                </span>
                <span className="min-w-0 [overflow-wrap:anywhere]">
                  <span className="block text-sm font-medium leading-relaxed text-rm-ink">
                    {paper.title || 'Untitled publication'}
                  </span>
                  <span className="mt-1 block text-xs text-rm-muted [overflow-wrap:anywhere]">
                    {paper.publication_year || 'Year unavailable'}
                    {journal ? ` · ${journal}` : ''}
                    {' · '}
                    {paper.cited_by_count ?? 0} citations
                  </span>
                </span>
                <span className="rm-chip col-start-2 justify-self-start rounded-full px-2 py-1 text-[11px] font-semibold sm:col-start-3 sm:row-start-1 sm:justify-self-end">
                  {paper.relevance_score ?? 0}% match
                </span>
              </summary>
              <div className="mt-3 min-w-0 space-y-3 text-xs leading-relaxed text-rm-ink-soft [overflow-wrap:anywhere] sm:ml-11">
                <p>{authors.length ? authors.join(', ') : 'Authors not available'}</p>
                <p>{paper.abstract || 'Abstract not available from OpenAlex.'}</p>
                <div className="flex flex-wrap items-center gap-2">
                  {doiUrl ? (
                    <a
                      href={doiUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="rm-link inline-flex items-center gap-1 font-medium underline underline-offset-2"
                    >
                      DOI <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : (
                    <span>DOI not available</span>
                  )}
                  <span
                    className={`rounded-full px-2 py-0.5 font-semibold ${
                      VERIFICATION_STYLES[verification.status] ||
                      VERIFICATION_STYLES['Unable to Verify']
                    }`}
                    title={verification.details}
                  >
                    {verification.status}
                  </span>
                  <span className="text-rm-muted">{verification.details}</span>
                </div>
              </div>
            </details>
          )
        })}
      </div>
    </details>
  )
}
