import { useState } from 'react'
import { ExternalLink, FileSearch, Loader2, Wrench } from 'lucide-react'
import { fetchTools } from '../services/api.js'

function scoreLabel(value) {
  return `${value ?? 0}/100`
}

export default function ToolRecommendationsPanel({ recommendations }) {
  const [tools, setTools] = useState(null)
  const [isLoadingTools, setIsLoadingTools] = useState(false)
  const [toolsError, setToolsError] = useState('')

  if (!recommendations?.tool_scores?.length) return null

  const assessmentsById = new Map(
    recommendations.tool_scores.map((assessment) => [assessment.tool_id, assessment]),
  )

  async function loadTools(event) {
    if (!event.currentTarget.open || tools || isLoadingTools) return
    setIsLoadingTools(true)
    setToolsError('')
    try {
      const result = await fetchTools()
      setTools(result.tools || [])
    } catch (error) {
      setToolsError(error.message || 'Could not load the research tool comparison.')
    } finally {
      setIsLoadingTools(false)
    }
  }

  return (
    <details className="rm-surface mt-4 rounded-xl border">
      <summary className="rm-control flex min-h-11 cursor-pointer items-center gap-2 rounded-xl px-3 py-3 text-sm font-semibold text-rm-ink sm:px-4">
        <Wrench className="h-4 w-4 text-rm-cyan" />
        Research tool fit: top recommendations and eight-tool comparison
      </summary>
      <div className="space-y-4 border-t border-rm-line p-3 sm:p-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-rm-muted">
            Analysis
          </p>
          <p className="mt-1 text-sm text-rm-ink-soft">
            {recommendations.identified_discipline} · {recommendations.research_type}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {(recommendations.research_activities || []).map((activity) => (
              <span
                key={activity}
                className="rm-chip rounded-full px-2.5 py-1 text-[11px] font-medium"
              >
                {activity}
              </span>
            ))}
          </div>
        </div>

        <div className="grid gap-3 md:grid-cols-3">
          {(recommendations.recommendations || []).map((tool, index) => (
            <article key={tool.tool_id} className="rm-surface-muted min-w-0 rounded-lg border p-3">
              <div className="flex items-start justify-between gap-2">
                <h4 className="min-w-0 text-sm font-semibold text-rm-ink [overflow-wrap:anywhere]">
                  {index + 1}. {tool.name}
                </h4>
                <span className="rm-chip shrink-0 rounded-full px-2 py-1 text-[11px] font-semibold">
                  {scoreLabel(tool.suitability_score)}
                </span>
              </div>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-rm-ink-soft">
                {(tool.reasons || []).map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            </article>
          ))}
        </div>

        <details
          className="rm-surface-muted rounded-lg border"
          onToggle={loadTools}
        >
          <summary className="flex min-h-11 cursor-pointer items-center gap-2 px-3 py-2 text-sm font-medium text-rm-ink">
            <FileSearch className="h-4 w-4 text-rm-cyan" />
            Compare all eight research tools
          </summary>
          <div className="border-t border-rm-line p-3">
            {isLoadingTools && (
              <p className="flex items-center gap-2 py-3 text-sm text-rm-muted" role="status">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading tool capabilities...
              </p>
            )}
            {toolsError && (
              <p className="py-2 text-sm text-rm-danger" role="alert">
                {toolsError}
              </p>
            )}
            {tools && (
              <div
                className="max-w-full overflow-x-auto rounded-lg border border-rm-line"
                tabIndex={0}
                aria-label="Scrollable research tool comparison matrix"
              >
                <table className="min-w-[58rem] w-full border-collapse text-left text-xs">
                  <thead className="rm-surface">
                    <tr className="border-b border-rm-line text-rm-muted">
                      <th scope="col" className="p-3 font-semibold">Tool and purpose</th>
                      <th scope="col" className="p-3 font-semibold">Suitability</th>
                      <th scope="col" className="p-3 font-semibold">Activity fit</th>
                      <th scope="col" className="p-3 font-semibold">Source / citation</th>
                      <th scope="col" className="p-3 font-semibold">Boolean search</th>
                      <th scope="col" className="p-3 font-semibold">Large sets</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-rm-line">
                    {tools.map((tool) => {
                      const assessment = assessmentsById.get(tool.id)
                      return (
                        <tr key={tool.id} className="align-top text-rm-ink-soft">
                          <th scope="row" className="min-w-56 p-3 font-normal">
                            <a
                              href={tool.official_website}
                              target="_blank"
                              rel="noreferrer"
                              className="rm-link inline-flex items-center gap-1 font-semibold"
                            >
                              {tool.name}
                              <ExternalLink className="h-3 w-3" />
                            </a>
                            <p className="mt-1 leading-relaxed">{tool.primary_purpose}</p>
                          </th>
                          <td className="whitespace-nowrap p-3 font-semibold text-rm-ink">
                            {scoreLabel(assessment?.suitability_score)}
                          </td>
                          <td className="min-w-48 p-3">
                            {assessment?.matching_activities?.length
                              ? assessment.matching_activities.join(', ')
                              : 'No direct activity match'}
                          </td>
                          <td className="whitespace-nowrap p-3">
                            {scoreLabel(assessment?.score_breakdown?.source_availability)}
                            {' / '}
                            {scoreLabel(assessment?.score_breakdown?.citation_support)}
                          </td>
                          <td className="p-3">
                            {tool.supports_boolean_queries ? 'Supported' : 'Not supported'}
                          </td>
                          <td className="p-3">
                            {tool.supports_large_paper_sets ? 'Supported' : 'Not supported'}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
            {tools && (
              <p className="mt-3 text-xs leading-relaxed text-rm-muted">
                {recommendations.scoring_method}
              </p>
            )}
          </div>
        </details>
      </div>
    </details>
  )
}
