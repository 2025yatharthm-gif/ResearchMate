import { ExternalLink, UserRound } from 'lucide-react'
import BooleanQueriesPanel from './BooleanQueriesPanel.jsx'
import ClassificationPanel from './ClassificationPanel.jsx'
import PapersPanel from './PapersPanel.jsx'
import ResearchMateCore from './ResearchMateCore.jsx'
import ToolRecommendationsPanel from './ToolRecommendationsPanel.jsx'

const REPORT_SECTIONS = [
  ['introduction', 'Introduction'],
  ['background', 'Background'],
  ['existing_research', 'Existing research'],
  ['study_comparison', 'Study comparison'],
  ['common_findings', 'Common findings'],
  ['contradictory_findings', 'Contradictory findings'],
  ['research_gaps', 'Research gaps'],
  ['conclusion', 'Conclusion'],
  ['abstract_limitations', 'Evidence limitations'],
]

function CitedText({ text, references }) {
  const knownIds = new Set(references.map((reference) => reference.citation_id))
  const parts = text.split(/(\[P\d+\])/g)
  return parts.map((part, index) => {
    const citationId = /^\[(P\d+)\]$/.exec(part)?.[1]
    if (!citationId || !knownIds.has(citationId)) return part
    return (
      <a
        key={`${citationId}-${index}`}
        href={`#paper-${citationId}`}
        className="rm-link font-medium underline underline-offset-2"
      >
        {part}
      </a>
    )
  })
}

function ResearchReport({ report }) {
  const references = report.references || []
  return (
    <div className="space-y-5">
      {REPORT_SECTIONS.map(([key, title]) => (
        <section key={key}>
          <h3 className="text-sm font-semibold text-rm-ink">{title}</h3>
          <p className="mt-1 whitespace-pre-wrap text-sm leading-7 text-rm-ink-soft [overflow-wrap:anywhere]">
            <CitedText text={report[key] || ''} references={references} />
          </p>
        </section>
      ))}
      {references.length > 0 && (
        <section className="border-t border-rm-line pt-4">
          <h3 className="text-sm font-semibold text-rm-ink">References</h3>
          <ol className="mt-2 space-y-2">
            {references.map((reference) => (
              <li
                key={reference.citation_id}
                className="text-xs leading-relaxed text-rm-ink-soft [overflow-wrap:anywhere]"
              >
                <a
                  href={`#paper-${reference.citation_id}`}
                  className="rm-link font-semibold underline underline-offset-2"
                >
                  [{reference.citation_id}]
                </a>{' '}
                {reference.authors?.join(', ')}
                {reference.publication_year ? ` (${reference.publication_year}).` : '.'}{' '}
                {reference.title}
                {reference.journal ? `. ${reference.journal}.` : ''}
                {reference.doi ? ` DOI: ${reference.doi}` : ''}
              </li>
            ))}
          </ol>
        </section>
      )}
    </div>
  )
}

const CLAIM_STATUS_STYLES = {
  SUPPORTED: {
    label: 'Supported',
    badge: 'rm-claim-supported',
    dot: 'bg-rm-success',
  },
  PARTIALLY_SUPPORTED: {
    label: 'Partially supported',
    badge: 'rm-claim-partial',
    dot: 'bg-rm-warning',
  },
  INSUFFICIENT_EVIDENCE: {
    label: 'Insufficient evidence',
    badge: 'rm-claim-insufficient',
    dot: 'bg-rm-subtle',
  },
  CONTRADICTED: {
    label: 'Contradicted',
    badge: 'rm-claim-contradicted',
    dot: 'bg-rm-danger',
  },
}

function getDoiUrl(doi) {
  if (!doi) return null
  return `https://doi.org/${doi.replace(/^(https?:\/\/doi\.org\/|doi:)/i, '')}`
}

function ClaimEvidencePanel({ claims, references, papers }) {
  if (!Array.isArray(claims) || claims.length === 0) return null

  const papersById = new Map(papers.map((paper) => [paper.citation_id, paper]))
  const sectionTitles = Object.fromEntries(REPORT_SECTIONS)

  return (
    <details className="rm-surface-muted mt-5 overflow-hidden rounded-xl border">
      <summary className="flex min-h-11 cursor-pointer list-none flex-col items-start gap-1 px-3 py-3 hover:bg-rm-hover sm:flex-row sm:items-center sm:justify-between sm:gap-3 sm:px-4">
        <span className="text-sm font-semibold text-rm-ink">
          Claim-level evidence review <span className="font-normal text-rm-muted">({claims.length})</span>
        </span>
        <span className="text-xs text-rm-muted">Abstract-level assessment</span>
      </summary>
      <div className="space-y-2 border-t border-rm-line p-3">
        <p className="px-1 pb-1 text-xs leading-relaxed text-rm-muted">
          AI assessments use available abstracts, not necessarily full publication texts, and are not proof.
        </p>
        {claims.map((claim) => {
          const status = CLAIM_STATUS_STYLES[claim.evidence_status] || CLAIM_STATUS_STYLES.INSUFFICIENT_EVIDENCE
          const excerptRows = claim.evidence_excerpts || []
          const paperGroups = [
            ['Supporting publications', claim.supporting_paper_ids || []],
            ['Contradicting publications', claim.contradicting_paper_ids || []],
          ]

          return (
            <details key={claim.claim_id} className="rm-surface rounded-lg border">
              <summary className="flex min-h-11 min-w-0 cursor-pointer list-none items-start gap-2 p-2.5 sm:gap-3 sm:p-3">
                <span className={`mt-0.5 inline-flex shrink-0 items-center gap-1.5 rounded-full px-2 py-1 text-[11px] font-semibold ${status.badge}`}>
                  <span className={`h-1.5 w-1.5 rounded-full ${status.dot}`} />
                  {status.label}
                </span>
                <span className="min-w-0 flex-1 text-sm leading-relaxed text-rm-ink [overflow-wrap:anywhere]">
                  <span className="mr-2 font-mono text-[11px] text-rm-subtle">{claim.claim_id}</span>
                  <CitedText text={claim.claim_text} references={references} />
                  <span className="mt-1 block text-[11px] text-rm-muted">
                    {sectionTitles[claim.section] || claim.section}
                  </span>
                </span>
              </summary>
              <div className="min-w-0 space-y-3 border-t border-rm-line px-2.5 py-3 text-xs leading-relaxed text-rm-ink-soft sm:px-3 [overflow-wrap:anywhere]">
                <p>{claim.explanation}</p>
                {paperGroups.map(([label, citationIds]) =>
                  citationIds.length > 0 ? (
                    <div key={label}>
                      <p className="mb-1 font-semibold text-rm-muted">{label}</p>
                      <ul className="space-y-1">
                        {citationIds.map((citationId) => {
                          const paper = papersById.get(citationId)
                          if (!paper) return null
                          const doiUrl = getDoiUrl(paper.doi)
                          return (
                            <li key={citationId} className="flex flex-wrap items-center gap-x-2">
                              <a
                                href={`#paper-${citationId}`}
                                className="rm-link font-medium underline underline-offset-2"
                              >
                                [{citationId}] {paper.title || 'Untitled publication'}
                              </a>
                              {doiUrl && (
                                <a
                                  href={doiUrl}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="rm-link inline-flex items-center gap-1 underline underline-offset-2"
                                >
                                  DOI <ExternalLink className="h-3 w-3" />
                                </a>
                              )}
                            </li>
                          )
                        })}
                      </ul>
                    </div>
                  ) : null,
                )}
                {excerptRows.length > 0 && (
                  <div>
                    <p className="mb-1 font-semibold text-rm-muted">Relevant abstract excerpts</p>
                    <ul className="space-y-2">
                      {excerptRows.map((evidence, index) => {
                        const paper = papersById.get(evidence.citation_id)
                        return (
                          <li key={`${evidence.citation_id}-${index}`} className="rm-surface-muted rounded-md border p-2">
                            <p className="mb-1 text-[11px] font-medium text-rm-muted">
                              {evidence.relation === 'contradicting' ? 'Contradicting' : 'Supporting'} evidence
                              {paper ? ` · ${paper.title}` : ''}
                            </p>
                            <blockquote className="border-l-2 border-rm-line-strong pl-2">
                              {evidence.excerpt}
                            </blockquote>
                          </li>
                        )
                      })}
                    </ul>
                  </div>
                )}
              </div>
            </details>
          )
        })}
      </div>
    </details>
  )
}

export default function ChatMessage({ message, researchInput }) {
  const isUser = message.role === 'user'
  return (
    <article className={`flex min-w-0 gap-2 sm:gap-3 ${isUser ? 'justify-end' : 'rm-message-arrival justify-start'}`}>
      {!isUser && (
        <div className="rm-core-frame mt-1 h-8 w-8" role="img" aria-label="ResearchMate assistant">
          <ResearchMateCore size={25} decorative />
        </div>
      )}
      <div
        className={`min-w-0 max-w-3xl [overflow-wrap:anywhere] ${
          isUser
            ? 'rm-user-bubble max-w-[calc(100%-2.25rem)] rounded-2xl rounded-br-md px-3 py-3 sm:px-4'
            : 'rm-surface w-0 flex-1 rounded-2xl rounded-tl-md border p-3 sm:p-5'
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap text-sm leading-relaxed">{message.content}</p>
        ) : message.report ? (
          <>
            <ResearchReport report={message.report} />
            <ClaimEvidencePanel
              claims={message.report.claims}
              references={message.report.references || []}
              papers={message.papers || []}
            />
            <PapersPanel papers={message.papers || []} />
            {(message.classification ||
              message.boolean_queries?.length > 0 ||
              message.tool_recommendations) && (
              <details className="mt-4 border-t border-rm-line pt-3">
                <summary className="flex min-h-11 cursor-pointer items-center text-xs font-medium text-rm-muted">
                  Research classification, search strategy, and tool fit
                </summary>
                <div className="mt-3 space-y-4">
                  {message.classification && (
                    <ClassificationPanel
                      classification={message.classification}
                      input={researchInput}
                    />
                  )}
                  {message.boolean_queries?.length > 0 && (
                    <BooleanQueriesPanel queries={message.boolean_queries} />
                  )}
                  {message.tool_recommendations && (
                    <ToolRecommendationsPanel recommendations={message.tool_recommendations} />
                  )}
                </div>
              </details>
            )}
          </>
        ) : (
          <>
            <div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-rm-cyan">
              <ResearchMateCore size={17} decorative />
              ResearchMate Core
            </div>
            <p className="whitespace-pre-wrap text-sm leading-7 text-rm-ink-soft [overflow-wrap:anywhere]">
              {message.content}
            </p>
            <PapersPanel papers={message.papers || []} />
            {(message.classification ||
              message.boolean_queries?.length > 0 ||
              message.tool_recommendations) && (
              <details className="mt-4 border-t border-rm-line pt-3">
                <summary className="flex min-h-11 cursor-pointer items-center text-xs font-medium text-rm-muted">
                  Research classification, search strategy, and tool fit
                </summary>
                <div className="mt-3 space-y-4">
                  {message.classification && (
                    <ClassificationPanel
                      classification={message.classification}
                      input={researchInput}
                    />
                  )}
                  {message.boolean_queries?.length > 0 && (
                    <BooleanQueriesPanel queries={message.boolean_queries} />
                  )}
                  {message.tool_recommendations && (
                    <ToolRecommendationsPanel recommendations={message.tool_recommendations} />
                  )}
                </div>
              </details>
            )}
          </>
        )}
      </div>
      {isUser && (
        <div className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-rm-line bg-rm-surface-raised text-rm-muted sm:h-8 sm:w-8">
          <UserRound className="h-4 w-4" />
        </div>
      )}
    </article>
  )
}
